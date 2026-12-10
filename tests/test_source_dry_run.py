from datetime import datetime, timezone
from types import SimpleNamespace

from tc_alfabetizacao.config import Settings
from tc_alfabetizacao.finops import source_dry_run as dr


class FakeClient:
    """Simula o cliente do BigQuery: get_table devolve colunas, query devolve bytes."""

    def get_table(self, ref):
        return SimpleNamespace(schema=[SimpleNamespace(name="a"), SimpleNamespace(name="b")])

    def query(self, sql, job_config=None, location=None):
        assert job_config.dry_run is True
        bytes_ = 100 if "SELECT *" in sql else 40
        return SimpleNamespace(total_bytes_processed=bytes_)


def _settings():
    return Settings(
        project_id="proj",
        location="US",
        bucket=None,
        max_bytes_billed=1_000_000,
        source_project="fonte",
        source_dataset="ds",
        dataset_silver="silver",
        dataset_gold="gold",
        dataset_monitoring="monitoramento",
        runs_table="execucoes",
    )


def test_measure_table_separates_star_and_columns():
    r = dr.measure_table(FakeClient(), _settings(), "alunos")
    assert r["select_estrela"] == 100
    assert r["colunas"] == [("a", 40), ("b", 40)]


def test_format_md_sums_total_and_lists_columns():
    res = [
        {"tabela": "t1", "select_estrela": 1048576, "colunas": [("a", 10)]},
        {"tabela": "t2", "select_estrela": 1048576, "colunas": [("b", 20)]},
    ]
    md = dr.format_md(res, _settings(), datetime(2026, 11, 27, tzinfo=timezone.utc))
    assert "| **Total** | **2097152** | **2.00** |" in md
    assert "## Bytes por coluna: t1" in md
    assert "| b | 20 |" in md