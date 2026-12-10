"""Teste real do diário de execuções: grava 2 sucessos e 1 falha e lê de volta."""
import time
from pathlib import Path

from google.cloud import bigquery

from tc_alfabetizacao.config import load_settings
from tc_alfabetizacao.monitoring.run_log import new_run_id, track

OUTPUT = Path("evidence") / "run_log_smoke_test.md"
STAGE = "smoke_test"


def main() -> None:
    s = load_settings()
    client = bigquery.Client(project=s.project_id, location=s.location)
    table_id = s.runs_table_id

    for _ in range(2):
        with track(client, table_id, new_run_id(), STAGE, "tabela_exemplo") as rec:
            rec.linhas_lidas = 100
            rec.linhas_gravadas = 100
        time.sleep(1.1)  # garante run_id diferente (resolução de 1 segundo)

    try:
        with track(client, table_id, new_run_id(), STAGE, "tabela_exemplo"):
            raise RuntimeError("falha proposital do teste")
    except RuntimeError:
        pass  # esperado: o track já registrou a falha antes de repropagar

    rows = [dict(r) for r in client.list_rows(table_id)]
    rows = sorted((r for r in rows if r["etapa"] == STAGE), key=lambda r: r["inicio"])

    lines = [
        "# Evidência: diário de execuções (teste real)",
        "",
        f"Tabela: `{table_id}`",
        "",
        "| run_id | status | linhas_lidas | linhas_gravadas | duracao_s | erro |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['run_id']} | {r['status']} | {r['linhas_lidas']} | "
            f"{r['linhas_gravadas']} | {r['duracao_s']:.2f} | {r['erro'] or ''} |"
        )
    lines += ["", f"Total de linhas smoke_test: {len(rows)}"]
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()