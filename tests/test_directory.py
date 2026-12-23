from types import SimpleNamespace

from google.cloud import bigquery

from tc_alfabetizacao.bronze.directory import build_directory_query, copy_directory
from tc_alfabetizacao.config import Settings


class FakeJob:
    def __init__(self, rows):
        self.rows = rows

    def result(self):
        return self.rows


class FakeBigQuery:
    def __init__(self):
        self.queries = []
        self.table = SimpleNamespace(num_rows=12, description=None)
        self.updated = None

    def query(self, sql, job_config=None):
        self.queries.append((sql, job_config))
        return FakeJob([{"n": 12}] if "COUNT(*)" in sql else [])

    def get_table(self, table_id):
        assert table_id == "p.staging.diretorio_municipio"
        return self.table

    def update_table(self, table, fields):
        self.updated = (table, fields)


def test_build_directory_query_selects_only_two_columns():
    sql = build_directory_query("basedosdados.br_bd_diretorios_brasil.municipio")
    assert sql == (
        "SELECT id_municipio, sigla_uf "
        "FROM `basedosdados.br_bd_diretorios_brasil.municipio`"
    )


def test_directory_source_id():
    settings = Settings(
        "p", "US", "bucket", 1000, "basedosdados", "source", "silver", "gold",
        "monitoramento", "execucoes",
    )
    assert settings.directory_source_id == "basedosdados.br_bd_diretorios_brasil.municipio"


def test_copy_directory_uses_billing_limit_and_updates_description():
    settings = SimpleNamespace(
        directory_source_id="basedosdados.br_bd_diretorios_brasil.municipio",
        staging_table_id=lambda table: f"p.staging.{table}",
        max_bytes_billed=1000,
    )
    client = FakeBigQuery()
    assert copy_directory(client, settings) == (12, 12)
    copy_sql, copy_config = client.queries[0]
    count_sql, count_config = client.queries[1]
    assert copy_sql == build_directory_query(settings.directory_source_id)
    assert copy_config.destination.table_id == "diretorio_municipio"
    assert copy_config.write_disposition == bigquery.WriteDisposition.WRITE_TRUNCATE
    assert copy_config.maximum_bytes_billed == 1000
    assert count_sql == (
        "SELECT COUNT(*) AS n FROM `basedosdados.br_bd_diretorios_brasil.municipio`"
    )
    assert count_config.maximum_bytes_billed == 1000
    assert client.updated[0].description.startswith(
        "Cópia de basedosdados.br_bd_diretorios_brasil.municipio em "
    )
    assert client.updated[1] == ["description"]
