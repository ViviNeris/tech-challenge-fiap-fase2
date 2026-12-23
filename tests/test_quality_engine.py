from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from google.api_core.exceptions import BadRequest
from google.cloud import bigquery

from tc_alfabetizacao.quality.engine import (
    QualityGateError,
    Rule,
    RuleResult,
    evaluate,
    persist_results,
    run_quality_gate,
    run_rule,
)


class FakeJob:
    def __init__(self, rows=None):
        self.rows = rows

    def result(self):
        return self.rows


class FakeClient:
    def __init__(self, query_rows=None):
        self.query_rows = query_rows or {}
        self.queries = []
        self.loads = []

    def query(self, sql, job_config=None):
        self.queries.append((sql, job_config))
        rows = self.query_rows[sql]
        if isinstance(rows, Exception):
            raise rows
        return FakeJob(rows)

    def load_table_from_json(self, rows, table_id, job_config=None):
        self.loads.append((rows, table_id, job_config))
        return FakeJob()


def make_rule(name="first", severity="bloqueante", operator="<=", limit=0):
    return Rule(name, severity, "dados_inline", "Descrição da regra", name, operator, limit)


@pytest.mark.parametrize(
    ("value", "operator", "limit", "expected"),
    [(2, "<=", 2, True), (2, ">=", 2, True), (3, "<=", 2, False),
     (1, ">=", 2, False), (None, "<=", 2, False), (None, ">=", 2, False)],
)
def test_evaluate(value, operator, limit, expected):
    assert evaluate(value, operator, limit) is expected


@pytest.mark.parametrize(
    "changes", [{"severity": "crítica"}, {"operator": "="}, {"name": " "}],
)
def test_invalid_rule(changes):
    values = dict(name="first", severity="bloqueante", operator="<=")
    values.update(changes)
    with pytest.raises(ValueError):
        make_rule(**values)


def test_run_rule_returns_value_and_sets_billing_limit():
    client = FakeClient({"first": [{"valor": 2}]})
    assert run_rule(client, make_rule(), 1234) == 2.0
    assert client.queries[0][1].maximum_bytes_billed == 1234


@pytest.mark.parametrize(
    ("rows", "message"),
    [([], "exatamente uma linha"), ([{"valor": 1}, {"valor": 2}], "exatamente uma linha"),
     ([{"outro": 1}], "coluna 'valor'")],
)
def test_run_rule_rejects_invalid_result(rows, message):
    client = FakeClient({"first": rows})
    with pytest.raises(ValueError, match=message):
        run_rule(client, make_rule(), 1234)


def settings():
    return SimpleNamespace(max_bytes_billed=1234, quality_table_id="p.monitoramento.qualidade")


def test_quality_gate_returns_and_persists_approved_results():
    rules = [make_rule("first"), make_rule("second", operator=">=", limit=2)]
    client = FakeClient({"first": [{"valor": 0}], "second": [{"valor": 2}]})
    results = run_quality_gate(client, settings(), "run-1", rules)

    assert [result.status for result in results] == ["aprovada", "aprovada"]
    assert [sql for sql, _ in client.queries] == ["first", "second"]
    rows, table_id, config = client.loads[0]
    assert [row["regra"] for row in rows] == ["first", "second"]
    assert rows[0]["run_id"] == "run-1"
    assert rows[0]["erro"] is None
    assert rows[0]["executado_em"].endswith("+00:00")
    assert table_id == settings().quality_table_id
    assert config.write_disposition == bigquery.WriteDisposition.WRITE_APPEND
    assert config.create_disposition == bigquery.CreateDisposition.CREATE_IF_NEEDED
    assert len(client.loads) == 1


def test_quality_gate_allows_failed_informative_rule():
    client = FakeClient({"first": [{"valor": 1}]})
    results = run_quality_gate(
        client, settings(), "run-1", [make_rule(severity="informativa")]
    )
    assert results[0].status == "reprovada"
    assert client.loads[0][0][0]["status"] == "reprovada"


def test_quality_gate_runs_and_persists_after_blocking_failure():
    rules = [make_rule("first"), make_rule("second", severity="informativa")]
    client = FakeClient({"first": [{"valor": 1}], "second": [{"valor": 2}]})
    with pytest.raises(QualityGateError) as error:
        run_quality_gate(client, settings(), "run-1", rules)

    assert [sql for sql, _ in client.queries] == ["first", "second"]
    assert [row["regra"] for row in client.loads[0][0]] == ["first", "second"]
    assert [result.regra for result in error.value.failed] == ["first"]
    assert "first" in str(error.value)
    assert "1.0" in str(error.value)


@pytest.mark.parametrize(
    ("failure", "expected_error"),
    [(BadRequest("consulta inválida"), "consulta inválida"),
     ([], "exatamente uma linha")],
)
@pytest.mark.parametrize("severity", ["bloqueante", "informativa"])
def test_quality_gate_records_query_error_and_continues(failure, expected_error, severity):
    rules = [make_rule("first", severity=severity), make_rule("second")]
    client = FakeClient({"first": failure, "second": [{"valor": 0}]})

    if severity == "bloqueante":
        with pytest.raises(QualityGateError) as raised:
            run_quality_gate(client, settings(), "run-1", rules)
        assert [result.regra for result in raised.value.failed] == ["first"]
        assert expected_error in str(raised.value)
        assert "valor: None, erro:" in str(raised.value)
    else:
        results = run_quality_gate(client, settings(), "run-1", rules)
        assert [result.status for result in results] == ["reprovada", "aprovada"]

    assert [sql for sql, _ in client.queries] == ["first", "second"]
    assert len(client.loads) == 1
    rows = client.loads[0][0]
    assert [row["regra"] for row in rows] == ["first", "second"]
    assert rows[0]["status"] == "reprovada"
    assert rows[0]["valor"] is None
    assert expected_error in rows[0]["erro"]
    assert rows[1]["status"] == "aprovada"
    assert rows[1]["erro"] is None


def test_quality_gate_truncates_query_error_to_500_characters():
    client = FakeClient({"first": BadRequest("x" * 600)})
    results = run_quality_gate(
        client, settings(), "run-1", [make_rule(severity="informativa")]
    )
    assert len(results[0].erro) == 500
    assert client.loads[0][0][0]["erro"] == results[0].erro


def test_persist_results_skips_empty_list():
    client = FakeClient()
    persist_results(client, "p.monitoramento.qualidade", [])
    assert client.loads == []


def test_persist_results_keeps_null_value():
    client = FakeClient()
    result = RuleResult(
        "run-1", "first", "bloqueante", "dados_inline", None, "<=", 0,
        "reprovada", datetime(2026, 12, 23, tzinfo=timezone.utc), "Descrição da regra",
    )
    persist_results(client, "p.monitoramento.qualidade", [result])
    assert client.loads[0][0][0]["valor"] is None
    assert client.loads[0][0][0]["erro"] is None
