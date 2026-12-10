"""Relatório de evidência de uma carga Bronze, lido do diário de execuções."""
import sys
from pathlib import Path

from google.cloud import bigquery

from tc_alfabetizacao.bronze.extract import STAGE
from tc_alfabetizacao.config import load_settings


def build_report(rows: list, table_id: str, run_id: str) -> str:
    total_rows = sum(r["linhas_gravadas"] or 0 for r in rows)
    total_bytes = sum(r["bytes_gravados"] or 0 for r in rows)
    all_ok = bool(rows) and all(
        r["status"] == "sucesso" and r["linhas_lidas"] == r["linhas_gravadas"]
        for r in rows
    )
    lines = [
        f"# Evidência: carga Bronze `{run_id}`",
        "",
        f"Fonte do relatório: tabela `{table_id}` (diário de execuções).",
        "",
        "| tabela | status | linhas_lidas | linhas_gravadas | bytes_gravados | duracao_s |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        dur = f"{r['duracao_s']:.1f}" if r["duracao_s"] is not None else ""
        lines.append(
            f"| {r['tabela']} | {r['status']} | {r['linhas_lidas']} | "
            f"{r['linhas_gravadas']} | {r['bytes_gravados']} | {dur} |"
        )
    verdict = "OK" if all_ok else "FALHOU"
    lines += [
        "",
        f"- Tabelas na carga: {len(rows)}",
        f"- Total de linhas gravadas: {total_rows}",
        f"- Total gravado: {total_bytes / 1024**2:.2f} MiB",
        f"- Conferência linhas lidas = gravadas, todas com sucesso: **{verdict}**",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    s = load_settings()
    client = bigquery.Client(project=s.project_id, location=s.location)
    rows = [dict(r) for r in client.list_rows(s.runs_table_id)]
    rows = [r for r in rows if r["etapa"] == STAGE]
    run_id = sys.argv[1] if len(sys.argv) > 1 else max(r["run_id"] for r in rows)
    rows = sorted((r for r in rows if r["run_id"] == run_id), key=lambda r: r["inicio"])

    report = build_report(rows, s.runs_table_id, run_id)
    output = Path("evidence") / f"bronze_extract_{run_id}.md"
    output.parent.mkdir(exist_ok=True)
    output.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()