from datetime import datetime, timezone

import pytest
from google.cloud import bigquery

from tc_alfabetizacao.monitoring.run_log import new_run_id, track


class FakeJob:
    def result(self):
        return None


class FakeClient:
    def __init__(self):
        self.rows = []
        self.configs = []

    def load_table_from_json(self, rows, table_id, job_config=None):
        self.rows.extend(rows)
        self.configs.append(job_config)
        return FakeJob()


def test_new_run_id_format():
    now = datetime(2026, 12, 10, 17, 30, tzinfo=timezone.utc)
    assert new_run_id(now) == "20261210T173000Z"


def test_two_runs_leave_two_rows_and_append():
    client = FakeClient()
    for run_id in ("r1", "r2"):
        with track(client, "p.d.t", run_id, "bronze", "alunos") as rec:
            rec.linhas_lidas = 10
            rec.linhas_gravadas = 10
    assert [r["run_id"] for r in client.rows] == ["r1", "r2"]
    assert all(r["status"] == "sucesso" for r in client.rows)
    assert all(
        c.write_disposition == bigquery.WriteDisposition.WRITE_APPEND
        for c in client.configs
    )


def test_failure_is_logged_and_reraised():
    client = FakeClient()
    with pytest.raises(ValueError):
        with track(client, "p.d.t", "r1", "bronze", "alunos"):
            raise ValueError("boom")
    assert client.rows[0]["status"] == "falha"
    assert client.rows[0]["erro"] == "boom"