"""Executa as regras do Bronze e registra evidência das cópias verificadas."""

import sys
from collections import Counter
from pathlib import Path

from google.cloud import bigquery

from tc_alfabetizacao.bronze.load import TABLES
from tc_alfabetizacao.config import load_settings
from tc_alfabetizacao.monitoring.run_log import new_run_id, track
from tc_alfabetizacao.quality.bronze_rules import build_rules
from tc_alfabetizacao.quality.engine import QualityGateError, run_quality_gate


def _cell(value) -> str:
    return "" if value is None else str(value).replace("|", "\\|").replace("\n", " ")


def format_report(
    run_id: str, rows: list[dict], copies: dict[str, str],
    title: str = "qualidade do Bronze",
    stages: list[tuple[str, str]] | None = None,
) -> str:
    counts = Counter((row["severidade"], row["status"]) for row in rows)
    lines = [
        f"# Evidência: {title} `{run_id}`",
        "",
        f"Run ID: `{run_id}`",
        "",
    ]
    if stages is not None:
        lines.extend((
            "## Etapas do pipeline", "", "| etapa | resultado |", "|---|---|",
        ))
        lines.extend(f"| {_cell(stage)} | {_cell(result)} |" for stage, result in stages)
        lines.append("")
    lines.extend((
        "## Resultados", "",
        "| regra | severidade | tabela | valor | operador | limite | status | erro |",
        "|---|---|---|---:|:---:|---:|---|---|",
    ))
    for row in rows:
        lines.append("| " + " | ".join(
            _cell(row[column]) for column in (
                "regra", "severidade", "tabela", "valor", "operador", "limite",
                "status", "erro",
            )
        ) + " |")
    lines += [
        "",
        "## Contagem por severidade",
        "",
        "| severidade | aprovadas | reprovadas |",
        "|---|---:|---:|",
    ]
    for severity in ("bloqueante", "informativa"):
        lines.append(
            f"| {severity} | {counts[severity, 'aprovada']} | "
            f"{counts[severity, 'reprovada']} |"
        )
    lines += [
        "",
        "## Cópias usadas",
        "",
        "| tabela | descrição no staging |" if stages is None else "| tabela | descrição |",
        "|---|---|",
    ]
    for table, description in copies.items():
        lines.append(f"| {table} | {_cell(description)} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    settings = load_settings()
    client = bigquery.Client(project=settings.project_id, location=settings.location)
    run_id = new_run_id()
    failed = False
    try:
        with track(
            client, settings.runs_table_id, run_id,
            etapa="quality_bronze", tabela="staging",
        ):
            run_quality_gate(client, settings, run_id, build_rules(settings))
    except QualityGateError:
        failed = True

    rows = [
        dict(row) for row in client.list_rows(settings.quality_table_id)
        if row["run_id"] == run_id
    ]
    copies = {
        table: client.get_table(settings.staging_table_id(table)).description
        for table in TABLES
    }
    report = format_report(run_id, rows, copies)
    output = Path("evidence") / f"quality_bronze_{run_id}.md"
    output.parent.mkdir(exist_ok=True)
    output.write_text(report, encoding="utf-8")
    print(output)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
