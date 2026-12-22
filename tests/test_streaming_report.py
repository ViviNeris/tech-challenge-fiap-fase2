from datetime import datetime, timedelta, timezone

import pytest

from tc_alfabetizacao.streaming.report import (
    derive_duplicates,
    format_report,
    latency_stats,
    load_parquet_rows,
)


def test_latency_stats_with_known_values():
    produced = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)
    rows = [
        {
            "produced_at": produced.isoformat(),
            "publish_time": produced + timedelta(seconds=2),
            "ingested_at": produced + timedelta(seconds=7),
        },
        {
            "produced_at": produced.isoformat(),
            "publish_time": produced + timedelta(seconds=4),
            "ingested_at": produced + timedelta(seconds=13),
        },
    ]
    assert latency_stats(rows) == {
        "production_to_pubsub": {"min": 2, "mean": 3, "max": 4},
        "pubsub_to_ingestion": {"min": 5, "mean": 7, "max": 9},
        "total": {"min": 7, "mean": 10, "max": 13},
    }


def test_latency_stats_empty():
    assert latency_stats([]) == {
        segment: {"min": None, "mean": None, "max": None}
        for segment in ("production_to_pubsub", "pubsub_to_ingestion", "total")
    }


@pytest.mark.parametrize(
    ("rows_read", "accepted", "rejected", "expected"),
    [(31, 20, 8, 3), (31, 0, 8, 23)],
)
def test_derive_duplicates(rows_read, accepted, rejected, expected):
    assert derive_duplicates(rows_read, accepted, rejected) == expected


def test_derive_duplicates_rejects_negative_result():
    with pytest.raises(ValueError, match="negativas"):
        derive_duplicates(2, 2, 1)


def test_format_report_contains_counts_latency_and_explanation():
    produced = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)
    diary = {
        "inicio": produced,
        "linhas_lidas": 3,
        "linhas_gravadas": 1,
        "status": "sucesso",
    }
    accepted = [{
        "produced_at": produced.isoformat(),
        "publish_time": produced + timedelta(seconds=2),
        "ingested_at": produced + timedelta(seconds=7),
        "origem": "simulado",
    }]
    rejected = [{"motivo": "uf inexistente: ZZ"}]
    report = format_report("run-1", diary, accepted, rejected, "p.d.execucoes")

    assert "run-1" in report
    assert "2026-12-22 12:00:00 UTC" in report
    assert "| 3 | 1 | 1 | 1 | sucesso |" in report
    assert "produção → Pub/Sub" in report
    assert "Pub/Sub → ingestão" in report
    assert "| simulado | 1 |" in report
    assert "| uf inexistente: ZZ | 1 |" in report
    assert "## Como ler" in report
    assert "até 5 s" in report
    assert "contam como duplicadas" in report


def test_format_report_handles_no_accepted_events():
    diary = {
        "inicio": datetime(2026, 12, 22, tzinfo=timezone.utc),
        "linhas_lidas": 2,
        "linhas_gravadas": 0,
        "status": "sucesso",
    }
    report = format_report("run-2", diary, [], [], "p.d.execucoes")
    assert "| 2 | 0 | 0 | 2 | sucesso |" in report
    assert "sem eventos aceitos" in report


class EmptyStorage:
    def list_blobs(self, bucket, prefix):
        return []


def test_load_parquet_rows_treats_missing_prefix_as_empty():
    assert load_parquet_rows(EmptyStorage(), "bucket", "missing/") == []
