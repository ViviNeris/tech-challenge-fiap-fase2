from types import SimpleNamespace

import pytest
from google.cloud import bigquery

from tc_alfabetizacao.bronze.load import RowCountMismatchError, check_counts
from tc_alfabetizacao.silver.promote import ensure_silver_dataset, promote_table


class FakeJob:
    def result(self):
        return None


class FakeClient:
    def __init__(self, candidate_rows=10, silver_rows=10):
        self.candidate = SimpleNamespace(num_rows=candidate_rows)
        self.silver = SimpleNamespace(num_rows=silver_rows, description=None)
        self.copies = []
        self.updated = []
        self.datasets = []

    def get_table(self, table_id):
        return self.candidate if table_id == "p.staging.silver_alunos" else self.silver

    def copy_table(self, source, destination, job_config):
        self.copies.append((source, destination, job_config))
        return FakeJob()

    def update_table(self, table, fields):
        self.updated.append((table, fields))

    def create_dataset(self, dataset, exists_ok):
        self.datasets.append((dataset, exists_ok))


def settings():
    return SimpleNamespace(
        project_id="p", dataset_silver="silver", location="US",
        candidate_table_id=lambda entity: f"p.staging.silver_{entity}",
        silver_table_id=lambda entity: f"p.silver.{entity}",
    )


def test_ensure_silver_dataset_creates_in_configured_location():
    client = FakeClient()
    ensure_silver_dataset(client, settings())
    dataset, exists_ok = client.datasets[0]
    assert (dataset.project, dataset.dataset_id) == ("p", "silver")
    assert dataset.location == "US"
    assert exists_ok is True


def test_promote_table_truncates_and_records_both_runs():
    client = FakeClient()
    counts = promote_table(client, settings(), "alunos", "bronze-1", "quality-1")
    assert counts == (10, 10)
    source, destination, config = client.copies[0]
    assert (source, destination) == ("p.staging.silver_alunos", "p.silver.alunos")
    assert config.write_disposition == bigquery.WriteDisposition.WRITE_TRUNCATE
    assert "Bronze run_id=bronze-1" in client.silver.description
    assert "pelo run quality-1" in client.silver.description
    assert client.updated == [(client.silver, ["description"])]


def test_check_counts_rejects_promotion_mismatch():
    client = FakeClient(candidate_rows=10, silver_rows=9)
    counts = promote_table(client, settings(), "alunos", "bronze-1", "quality-1")
    with pytest.raises(RowCountMismatchError):
        check_counts("alunos", *counts)
