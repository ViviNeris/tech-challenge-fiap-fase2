import pytest

from tc_alfabetizacao.bronze.extract import (
    build_destination_uri,
    ensure_destination_empty,
)


class FakeGcs:
    def __init__(self, blobs):
        self._blobs = blobs

    def list_blobs(self, bucket, prefix=None, max_results=None):
        return self._blobs


def test_destination_uri_has_table_and_run_id():
    uri = build_destination_uri("b", "alunos", "r1")
    assert uri == "gs://b/bronze/alunos/run_id=r1/part-*.parquet"


def test_refuses_existing_destination():
    with pytest.raises(FileExistsError):
        ensure_destination_empty(FakeGcs([object()]), "b", "bronze/alunos/run_id=r1/")


def test_allows_empty_destination():
    ensure_destination_empty(FakeGcs([]), "b", "bronze/alunos/run_id=r1/")