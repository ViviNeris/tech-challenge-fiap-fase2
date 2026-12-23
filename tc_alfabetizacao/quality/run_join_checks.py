"""Executa verificações dos joins e grava evidência das cópias usadas."""

import sys
from pathlib import Path

from google.cloud import bigquery

from tc_alfabetizacao.bronze.load import TABLES
from tc_alfabetizacao.config import load_settings
from tc_alfabetizacao.monitoring.run_log import new_run_id, track
from tc_alfabetizacao.quality.engine import QualityGateError, run_quality_gate
from tc_alfabetizacao.quality.join_checks import build_rules
from tc_alfabetizacao.quality.run_bronze_checks import format_report


def main() -> None:
    settings = load_settings()
    client = bigquery.Client(project=settings.project_id, location=settings.location)
    run_id = new_run_id()
    failed = False
    try:
        with track(
            client, settings.runs_table_id, run_id,
            etapa="quality_joins", tabela="staging",
        ):
            run_quality_gate(client, settings, run_id, build_rules(settings))
    except QualityGateError:
        failed = True

    rows = sorted(
        (
            dict(row) for row in client.list_rows(settings.quality_table_id)
            if row["run_id"] == run_id
        ),
        key=lambda row: (row["tabela"], row["regra"]),
    )
    copies = {
        table: client.get_table(settings.staging_table_id(table)).description
        for table in (*TABLES, "diretorio_municipio")
    }
    report = format_report(run_id, rows, copies, title="qualidade dos joins")
    output = Path("evidence") / f"quality_joins_{run_id}.md"
    output.parent.mkdir(exist_ok=True)
    output.write_text(report, encoding="utf-8")
    print(output)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
