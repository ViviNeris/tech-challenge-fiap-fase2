from types import SimpleNamespace
from contextlib import contextmanager

import pytest

from tc_alfabetizacao.quality.engine import QualityGateError
from tc_alfabetizacao.quality.run_bronze_checks import format_report
from tc_alfabetizacao.silver import build
from tc_alfabetizacao.silver.build import bronze_run_id_of, estimate_bytes


class FakeJob:
    def __init__(self, estimated):
        self.total_bytes_processed = estimated


class FakeClient:
    def __init__(self, description="", estimated=100):
        self.description = description
        self.estimated = estimated
        self.queries = []

    def get_table(self, table_id):
        assert table_id == "p.staging.alunos"
        return SimpleNamespace(description=self.description)

    def query(self, sql, job_config=None):
        self.queries.append((sql, job_config))
        return FakeJob(self.estimated)


def settings(limit=1000):
    return SimpleNamespace(
        staging_table_id=lambda table: f"p.staging.{table}",
        max_bytes_billed=limit,
    )


def test_bronze_run_id_of_extracts_id():
    client = FakeClient("Cópia do Bronze run_id=20261223T151246Z")
    assert bronze_run_id_of(client, settings(), "alunos") == "20261223T151246Z"


@pytest.mark.parametrize("description", ["", "Cópia do Bronze", "run_id=inválido"])
def test_bronze_run_id_of_requires_valid_id(description):
    with pytest.raises(ValueError, match="sem run_id válido"):
        bronze_run_id_of(FakeClient(description), settings(), "alunos")


def test_estimate_bytes_uses_dry_run_without_cache():
    client = FakeClient(estimated=100)
    assert estimate_bytes(client, "SELECT 1", settings()) == 100
    sql, job_config = client.queries[0]
    assert sql == "SELECT 1"
    assert job_config.dry_run is True
    assert job_config.use_query_cache is False


def test_estimate_bytes_rejects_over_limit():
    client = FakeClient(estimated=1001)
    with pytest.raises(ValueError, match="Estimativa de 1001 bytes supera o teto de 1000"):
        estimate_bytes(client, "SELECT 1", settings())


@contextmanager
def fake_track(*args, **kwargs):
    yield SimpleNamespace(linhas_lidas=None, linhas_gravadas=None)


@pytest.mark.parametrize("fails", [False, True])
def test_run_gate_returns_status_and_uses_track(monkeypatch, fails):
    calls = []

    def track(*args, **kwargs):
        calls.append(kwargs)
        return fake_track()

    def quality_gate(*args):
        if fails:
            raise QualityGateError([])

    monkeypatch.setattr(build, "track", track)
    monkeypatch.setattr(build, "run_quality_gate", quality_gate)
    gate_settings = SimpleNamespace(runs_table_id="p.monitoramento.execucoes")
    assert build.run_gate(object(), gate_settings, "run-1", "quality_silver", []) is not fails
    assert calls == [{"etapa": "quality_silver", "tabela": "staging"}]


def test_pipeline_stages_fills_missing_results():
    assert build.pipeline_stages({"portão do Bronze": "reprovada"}) == [
        ("portão do Bronze", "reprovada"),
        ("portão dos joins", "não executada"),
        ("construção das candidatas", "não executada"),
        ("portão da Silver", "não executada"),
        ("promoção para a silver", "não executada"),
    ]


def test_format_report_stages_are_optional():
    plain = format_report("run-1", [], {})
    assert "## Etapas do pipeline" not in plain
    assert "Run ID: `run-1`\n\n## Resultados" in plain
    with_stages = format_report("run-1", [], {}, stages=[("portão do Bronze", "aprovada")])
    assert "## Etapas do pipeline\n\n| etapa | resultado |" in with_stages
    assert "| portão do Bronze | aprovada |" in with_stages
    assert with_stages.index("## Etapas do pipeline") < with_stages.index("## Resultados")


@pytest.mark.parametrize("failed_gate", ["quality_bronze", "quality_joins", "quality_silver"])
def test_main_stops_after_first_failed_gate(monkeypatch, tmp_path, failed_gate):
    calls = []
    gate_settings = SimpleNamespace(
        project_id="p", location="US", quality_table_id="p.monitoramento.qualidade",
        staging_table_id=lambda table: f"p.staging.{table}",
    )

    class PipelineClient:
        def get_table(self, table_id):
            assert table_id.startswith("p.staging.")
            return SimpleNamespace(description=f"Cópia do Bronze run_id=20261223T151246Z")

        def list_rows(self, table_id):
            return []

    monkeypatch.setattr(build, "load_settings", lambda: gate_settings)
    monkeypatch.setattr(build.bigquery, "Client", lambda **kwargs: PipelineClient())
    monkeypatch.setattr(build, "new_run_id", lambda: "20261228T120000Z")
    monkeypatch.setattr(build, "Path", lambda name: tmp_path / name)
    monkeypatch.setattr(build, "send_alert", lambda *args: False)
    monkeypatch.setattr(build.bronze_rules, "build_rules", lambda settings: [])
    monkeypatch.setattr(build.join_checks, "build_rules", lambda settings: [])
    monkeypatch.setattr(build.silver_rules, "build_rules", lambda settings: [])
    monkeypatch.setattr(
        build, "run_gate",
        lambda client, settings, run_id, etapa, rules:
            calls.append(etapa) or etapa != failed_gate,
    )
    monkeypatch.setattr(
        build, "build_candidates",
        lambda client, settings, run_id:
            calls.append("silver_build") or {"silver_alunos": "candidata desta execução"},
    )
    monkeypatch.setattr(build, "ensure_silver_dataset", lambda *args: calls.append("ensure"))

    with pytest.raises(SystemExit) as error:
        build.main()
    assert error.value.code == 1
    assert "ensure" not in calls
    expected = ["quality_bronze", "quality_joins", "silver_build", "quality_silver"]
    assert calls == expected[:expected.index(failed_gate) + 1]
    report = (tmp_path / "evidence" / "silver_pipeline_20261228T120000Z.md").read_text()
    assert f"| {dict(quality_bronze='portão do Bronze', quality_joins='portão dos joins', quality_silver='portão da Silver')[failed_gate]} | reprovada |" in report
    if failed_gate != "quality_silver":
        assert "silver_alunos | candidata desta execução" not in report


def test_main_promotes_six_entities_after_gates(monkeypatch, tmp_path):
    promoted = []
    records = []
    gate_settings = SimpleNamespace(
        project_id="p", location="US", quality_table_id="p.monitoramento.qualidade",
        runs_table_id="p.monitoramento.execucoes",
        staging_table_id=lambda table: f"p.staging.{table}",
        silver_table_id=lambda entity: f"p.silver.{entity}",
    )

    class PipelineClient:
        def get_table(self, table_id):
            if table_id.startswith("p.silver."):
                return SimpleNamespace(description=f"promovida {table_id}")
            return SimpleNamespace(description="Cópia do Bronze run_id=20261223T151246Z")

        def list_rows(self, table_id):
            base = dict(
                run_id="20261228T120000Z", severidade="bloqueante", valor=1,
                operador=">=", limite=1, status="aprovada", erro=None,
            )
            return [
                {**base, "tabela": "z", "regra": "z"},
                {**base, "tabela": "a", "regra": "a"},
                {**base, "run_id": "older", "tabela": "b", "regra": "b"},
            ]

    @contextmanager
    def track(*args, **kwargs):
        record = SimpleNamespace(linhas_lidas=None, linhas_gravadas=None)
        records.append((kwargs, record))
        yield record

    monkeypatch.setattr(build, "load_settings", lambda: gate_settings)
    monkeypatch.setattr(build.bigquery, "Client", lambda **kwargs: PipelineClient())
    monkeypatch.setattr(build, "new_run_id", lambda: "20261228T120000Z")
    monkeypatch.setattr(build, "Path", lambda name: tmp_path / name)
    monkeypatch.setattr(
        build, "send_alert",
        lambda *args: pytest.fail("Alerta não deve ser enviado após aprovação"),
    )
    monkeypatch.setattr(build, "track", track)
    monkeypatch.setattr(build.bronze_rules, "build_rules", lambda settings: [])
    monkeypatch.setattr(build.join_checks, "build_rules", lambda settings: [])
    monkeypatch.setattr(build.silver_rules, "build_rules", lambda settings: [])
    monkeypatch.setattr(build, "run_gate", lambda *args: True)
    monkeypatch.setattr(
        build, "build_candidates",
        lambda *args: {f"silver_{entity}": f"candidata {entity}"
                       for entity, _ in build.ENTITIES},
    )
    monkeypatch.setattr(build, "ensure_silver_dataset", lambda *args: None)

    def promote(client, settings, entity, bronze_run_id, quality_run_id):
        promoted.append((entity, bronze_run_id, quality_run_id))
        return 10, 10

    monkeypatch.setattr(build, "promote_table", promote)
    build.main()
    assert [entity for entity, _, _ in promoted] == [entity for entity, _ in build.ENTITIES]
    assert all(bronze == "20261223T151246Z" and quality == "20261228T120000Z"
               for _, bronze, quality in promoted)
    assert [kwargs["etapa"] for kwargs, _ in records] == ["silver_promote"] * 6
    assert all((record.linhas_lidas, record.linhas_gravadas) == (10, 10)
               for _, record in records)
    report = (tmp_path / "evidence" / "silver_pipeline_20261228T120000Z.md").read_text()
    assert "| promoção para a silver | concluída |" in report
    assert report.index("| a | bloqueante") < report.index("| z | bloqueante")
    assert "| b | bloqueante" not in report
    assert report.count("| silver.") == 6


def patch_pipeline_for_gate_tests(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    gate_settings = SimpleNamespace(
        project_id="p", location="US", quality_table_id="p.monitoramento.qualidade",
        staging_table_id=lambda table: f"p.staging.{table}",
    )

    class PipelineClient:
        def get_table(self, table_id):
            return SimpleNamespace(description="Cópia do Bronze run_id=20261223T151246Z")

        def list_rows(self, table_id):
            return []

    monkeypatch.setattr(build, "load_settings", lambda: gate_settings)
    monkeypatch.setattr(build.bigquery, "Client", lambda **kwargs: PipelineClient())
    monkeypatch.setattr(build, "new_run_id", lambda: "20261228T120000Z")
    monkeypatch.setattr(build, "send_alert", lambda *args: False)
    monkeypatch.setattr(build.bronze_rules, "build_rules", lambda settings: [])
    monkeypatch.setattr(build.join_checks, "build_rules", lambda settings: [])
    monkeypatch.setattr(
        build, "build_candidates",
        lambda *args: pytest.fail("Candidatas não devem ser construídas"),
    )
    return tmp_path / "evidence" / "silver_pipeline_20261228T120000Z.md"


def test_main_reports_interrupted_join_gate_and_propagates_error(monkeypatch, tmp_path):
    report_path = patch_pipeline_for_gate_tests(monkeypatch, tmp_path)
    alerts = []
    monkeypatch.setattr(
        build, "send_alert", lambda settings, content: alerts.append(content) or True,
    )

    def run_gate(client, settings, run_id, etapa, rules):
        if etapa == "quality_joins":
            raise RuntimeError("falha no segundo portão")
        return True

    monkeypatch.setattr(build, "run_gate", run_gate)
    with pytest.raises(RuntimeError, match="falha no segundo portão"):
        build.main()

    report = report_path.read_text(encoding="utf-8")
    assert "| portão do Bronze | aprovada |" in report
    assert "| portão dos joins | interrompida por erro |" in report
    for stage in ("construção das candidatas", "portão da Silver", "promoção para a silver"):
        assert f"| {stage} | não executada |" in report
    assert len(alerts) == 1
    assert "portão dos joins: interrompida por erro" in alerts[0]
    assert "Relatório: evidence/silver_pipeline_20261228T120000Z.md" in alerts[0]


def test_main_reports_rejected_gate_without_interruption(monkeypatch, tmp_path):
    report_path = patch_pipeline_for_gate_tests(monkeypatch, tmp_path)
    alerts = []
    monkeypatch.setattr(
        build, "send_alert", lambda settings, content: alerts.append(content) or True,
    )
    monkeypatch.setattr(build, "run_gate", lambda *args: False)

    with pytest.raises(SystemExit) as error:
        build.main()
    assert error.value.code == 1

    report = report_path.read_text(encoding="utf-8")
    assert "| portão do Bronze | reprovada |" in report
    assert "interrompida por erro" not in report
    for stage in ("portão dos joins", "construção das candidatas", "portão da Silver", "promoção para a silver"):
        assert f"| {stage} | não executada |" in report
    assert len(alerts) == 1
    assert "portão do Bronze: reprovada" in alerts[0]
