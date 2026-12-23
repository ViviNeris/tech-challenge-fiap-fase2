from io import BytesIO
from types import SimpleNamespace

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from google.cloud import bigquery

from tc_alfabetizacao.bronze.load import (
    RowCountMismatchError,
    check_counts,
    count_parquet_rows,
    ensure_staging_dataset,
    latest_run_id,
    load_table,
)
from tc_alfabetizacao.config import Settings


class FakeBlob:
    def __init__(self, name, content=None):
        self.name = name
        self.content = content

    def open(self, mode):
        assert mode == "rb"
        return BytesIO(self.content)


class FakeStorage:
    def __init__(self, blobs):
        self.blobs = blobs

    def list_blobs(self, bucket, prefix=None):
        assert bucket == "bucket"
        return (blob for blob in self.blobs if blob.name.startswith(prefix))


class FakeJob:
    def result(self):
        return None


class FakeBigQuery:
    def __init__(self):
        self.loads = []
        self.updated = None
        self.dataset = None
        self.table = SimpleNamespace(num_rows=2, description=None)

    def load_table_from_uri(self, uri, table_id, job_config=None):
        self.loads.append((uri, table_id, job_config))
        return FakeJob()

    def get_table(self, table_id):
        assert table_id == "p.staging.alunos"
        return self.table

    def update_table(self, table, fields):
        self.updated = (table, fields)

    def create_dataset(self, dataset, exists_ok=False):
        self.dataset = (dataset, exists_ok)


def test_latest_run_id_chooses_greatest():
    storage = FakeStorage([
        FakeBlob("bronze/alunos/run_id=20261201/part-0.parquet"),
        FakeBlob("bronze/alunos/run_id=20261203/part-0.parquet"),
        FakeBlob("bronze/uf/run_id=20261204/part-0.parquet"),
    ])
    assert latest_run_id(storage, "bucket", "alunos") == "20261203"


def test_latest_run_id_rejects_missing_blobs():
    with pytest.raises(ValueError, match="Nenhuma execução Bronze"):
        latest_run_id(FakeStorage([]), "bucket", "alunos")


def test_check_counts_accepts_equal_and_rejects_different():
    check_counts("alunos", 2, 2)
    with pytest.raises(RowCountMismatchError, match="alunos"):
        check_counts("alunos", 2, 1)


def test_staging_table_id():
    settings = Settings(
        "p", "US", "bucket", 1000, "source", "dataset", "silver", "gold",
        "monitoramento", "execucoes",
    )
    assert settings.staging_table_id("alunos") == "p.staging.alunos"


def test_load_table_counts_parquet_and_updates_description():
    buffer = BytesIO()
    pq.write_table(pa.table({"id": [1, 2]}), buffer)
    storage = FakeStorage([
        FakeBlob("bronze/alunos/run_id=r2/part-0.parquet", buffer.getvalue()),
        FakeBlob("bronze/alunos/run_id=r2/_SUCCESS"),
    ])
    settings = SimpleNamespace(
        bucket="bucket", staging_table_id=lambda table: f"p.staging.{table}",
    )
    assert count_parquet_rows(storage, "bucket", "alunos", "r2") == 2
    bq = FakeBigQuery()
    assert load_table(bq, storage, settings, "alunos") == ("r2", 2, 2)
    uri, table_id, job_config = bq.loads[0]
    assert uri == "gs://bucket/bronze/alunos/run_id=r2/*.parquet"
    assert table_id == "p.staging.alunos"
    assert job_config.source_format == bigquery.SourceFormat.PARQUET
    assert job_config.write_disposition == bigquery.WriteDisposition.WRITE_TRUNCATE
    assert bq.updated[0].description == "Cópia do Bronze run_id=r2"
    assert bq.updated[1] == ["description"]


def test_ensure_staging_dataset_sets_seven_day_expiration():
    bq = FakeBigQuery()
    settings = SimpleNamespace(project_id="p", dataset_staging="staging", location="US")
    ensure_staging_dataset(bq, settings)
    dataset, exists_ok = bq.dataset
    assert dataset.reference.project == "p"
    assert dataset.reference.dataset_id == "staging"
    assert dataset.location == "US"
    assert dataset.default_table_expiration_ms == 7 * 24 * 60 * 60 * 1000
    assert exists_ok is True
