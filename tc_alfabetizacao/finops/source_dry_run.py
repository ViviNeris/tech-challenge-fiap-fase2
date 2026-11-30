"""Dry run das tabelas de origem: estima os bytes que uma consulta leria.

Não lê dados e não gera custo. O resultado vira evidência para o FinOps.
"""
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

from google.cloud import bigquery

from tc_alfabetizacao.config import Settings, load_settings

TABLES = [
    "alunos",
    "municipio",
    "uf",
    "meta_alfabetizacao_brasil",
    "meta_alfabetizacao_uf",
    "meta_alfabetizacao_municipio",
    "dicionario",
]
OUTPUT = Path("evidence") / "source_dry_run.md"
MIB = 1024 * 1024


def estimate_bytes(client, sql: str, location, max_bytes: int) -> int:
    """Dry run de uma consulta. Devolve os bytes que ela leria."""
    cfg = bigquery.QueryJobConfig(
        dry_run=True, use_query_cache=False, maximum_bytes_billed=max_bytes
    )
    job = client.query(sql, job_config=cfg, location=location)
    return int(job.total_bytes_processed)


def measure_table(client, s: Settings, nome: str) -> Dict:
    """Mede SELECT * e cada coluna isolada de uma tabela de origem."""
    ref = f"{s.source_project}.{s.source_dataset}.{nome}"
    esquema = client.get_table(ref).schema  # metadados: sem custo
    total = estimate_bytes(client, f"SELECT * FROM `{ref}`", s.location, s.max_bytes_billed)
    por_coluna = [
        (c.name, estimate_bytes(client, f"SELECT `{c.name}` FROM `{ref}`", s.location, s.max_bytes_billed))
        for c in esquema
    ]
    return {"tabela": nome, "select_estrela": total, "colunas": por_coluna}


def format_md(resultados: List[Dict], s: Settings, quando: datetime) -> str:
    """Monta o relatório em Markdown (função pura, fácil de testar)."""
    linhas = [
        "# Dry run das tabelas de origem",
        "",
        f"- Data (UTC): {quando.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- Projeto de cobrança: {s.project_id}",
        f"- Fonte: {s.source_project}.{s.source_dataset}",
        f"- Localização: {s.location}",
        "- Observação: o dry run não gera custo. A cobrança real tem mínimo de 10 MB por tabela lida.",
        "",
        "## Resumo: SELECT * por tabela",
        "",
        "| Tabela | Bytes | MiB |",
        "|---|---:|---:|",
    ]
    soma = 0
    for r in resultados:
        soma += r["select_estrela"]
        linhas.append(f"| {r['tabela']} | {r['select_estrela']} | {r['select_estrela'] / MIB:.2f} |")
    linhas.append(f"| **Total** | **{soma}** | **{soma / MIB:.2f}** |")
    for r in resultados:
        linhas += ["", f"## Bytes por coluna: {r['tabela']}", "", "| Coluna | Bytes | MiB |", "|---|---:|---:|"]
        for nome, b in r["colunas"]:
            linhas.append(f"| {nome} | {b} | {b / MIB:.2f} |")
    return "\n".join(linhas) + "\n"


def main() -> None:
    s = load_settings()
    if not s.location:
        raise SystemExit("Defina GCP_LOCATION=US no .env antes de rodar.")
    client = bigquery.Client(project=s.project_id)
    resultados = [measure_table(client, s, t) for t in TABLES]
    relatorio = format_md(resultados, s, datetime.now(timezone.utc))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(relatorio, encoding="utf-8")
    print(relatorio)
    print(f"Relatório salvo em {OUTPUT}")


if __name__ == "__main__":
    main()