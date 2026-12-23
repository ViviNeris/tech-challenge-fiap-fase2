from types import SimpleNamespace

import pytest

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
