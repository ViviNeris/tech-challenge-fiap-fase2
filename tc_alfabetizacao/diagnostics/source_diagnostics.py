"""Diagnóstico das tabelas de origem (tarefa 1.6).

Cada consulta passa por dry run antes de rodar. Só lê colunas necessárias
e respeita MAX_BYTES_BILLED. O resultado vira evidência em Markdown.
"""
from datetime import datetime, timezone
from pathlib import Path

from google.cloud import bigquery

from tc_alfabetizacao.config import ConfigError, load_settings

OUTPUT = Path("evidence") / "source_diagnostics.md"


def build_queries(source: str) -> dict[str, str]:
    """Título da checagem -> SQL. Cada uma responde uma pergunta do diagnóstico."""
    return {
        "1. Tamanho de id_municipio em alunos": f"""
            SELECT LENGTH(id_municipio) AS length, COUNT(*) AS row_count
            FROM `{source}.alunos` GROUP BY length ORDER BY length""",
        "2. Tamanho de id_municipio em municipio": f"""
            SELECT LENGTH(id_municipio) AS length, COUNT(*) AS row_count
            FROM `{source}.municipio` GROUP BY length ORDER BY length""",
        "3. Anos, redes e séries em alunos": f"""
            SELECT ano, rede, serie, COUNT(*) AS row_count
            FROM `{source}.alunos` GROUP BY ano, rede, serie ORDER BY ano, rede, serie""",
        "4. Nulos em alunos": f"""
            SELECT COUNT(*) AS total,
                   COUNTIF(proficiencia IS NULL) AS null_proficiencia,
                   COUNTIF(peso_aluno IS NULL) AS null_peso_aluno,
                   COUNTIF(alfabetizado IS NULL) AS null_alfabetizado,
                   COUNTIF(rede IS NULL) AS null_rede
            FROM `{source}.alunos`""",
        "5. Dicionário (rede, serie, alfabetizado)": f"""
            SELECT id_tabela, nome_coluna, chave, cobertura_temporal, valor
            FROM `{source}.dicionario`
            WHERE nome_coluna IN ('rede', 'serie', 'alfabetizado')
            ORDER BY id_tabela, nome_coluna, chave""",
        "6. Anos, redes e séries em uf": f"""
            SELECT ano, rede, serie, COUNT(*) AS row_count
            FROM `{source}.uf` GROUP BY ano, rede, serie ORDER BY ano, rede, serie""",
    }

def build_round2_queries(source: str) -> dict[str, str]:
    """Segunda rodada: significado das colunas de presença, nulos cruzados, prefixos de UF e metas."""
    years = range(2024, 2031)
    null_meta = ", ".join(f"COUNTIF(meta_alfabetizacao_{y} IS NULL) AS null_{y}" for y in years)
    return {
        "7. Dicionário (presenca, preenchimento_caderno, caderno)": f"""
            SELECT id_tabela, nome_coluna, chave, cobertura_temporal, valor
            FROM `{source}.dicionario`
            WHERE id_tabela = 'alunos'
              AND nome_coluna IN ('presenca', 'preenchimento_caderno', 'caderno')
            ORDER BY nome_coluna, chave""",
        "8. Presença, caderno, proficiência nula e alfabetizado (alunos)": f"""
            SELECT presenca, preenchimento_caderno,
                   proficiencia IS NULL AS proficiencia_nula,
                   alfabetizado, COUNT(*) AS row_count
            FROM `{source}.alunos`
            GROUP BY 1, 2, 3, 4 ORDER BY 1, 2, 3, 4""",
        "9. Os nulos de proficiência e peso coincidem?": f"""
            SELECT COUNTIF(proficiencia IS NULL AND peso_aluno IS NULL) AS ambos_nulos,
                   COUNTIF(proficiencia IS NULL AND peso_aluno IS NOT NULL) AS so_proficiencia_nula,
                   COUNTIF(proficiencia IS NOT NULL AND peso_aluno IS NULL) AS so_peso_nulo
            FROM `{source}.alunos`""",
        "10. Prefixos de UF no id_municipio (alunos)": f"""
            SELECT SUBSTR(id_municipio, 1, 2) AS prefixo_uf,
                   COUNT(DISTINCT id_municipio) AS municipios, COUNT(*) AS row_count
            FROM `{source}.alunos` GROUP BY prefixo_uf ORDER BY prefixo_uf""",
        "11. Meta Brasil (tabela inteira)": f"""
            SELECT * FROM `{source}.meta_alfabetizacao_brasil` ORDER BY ano, rede""",
        "12. Meta UF: redes, anos e nulos": f"""
            SELECT ano, rede, COUNT(*) AS row_count,
                   COUNTIF(taxa_alfabetizacao IS NULL) AS null_taxa, {null_meta}
            FROM `{source}.meta_alfabetizacao_uf` GROUP BY ano, rede ORDER BY ano, rede""",
        "13. Meta município: redes, anos e nulos": f"""
            SELECT ano, rede, COUNT(*) AS row_count,
                   COUNTIF(taxa_alfabetizacao IS NULL) AS null_taxa, {null_meta}
            FROM `{source}.meta_alfabetizacao_municipio` GROUP BY ano, rede ORDER BY ano, rede""",
        "14. Tipos das colunas-chave em todas as tabelas": f"""
            SELECT table_name, column_name, data_type
            FROM `{source}.INFORMATION_SCHEMA.COLUMNS`
            WHERE column_name IN ('id_municipio', 'sigla_uf', 'rede', 'serie', 'ano')
            ORDER BY table_name, column_name""",
    }

def run_query(client, sql: str, location: str, max_bytes: int):
    """Dry run primeiro; depois executa dentro do limite. Devolve (bytes, linhas)."""
    dry_cfg = bigquery.QueryJobConfig(
        dry_run=True, use_query_cache=False, maximum_bytes_billed=max_bytes
    )
    estimated = client.query(sql, job_config=dry_cfg, location=location).total_bytes_processed
    real_cfg = bigquery.QueryJobConfig(maximum_bytes_billed=max_bytes)
    rows = [dict(r) for r in client.query(sql, job_config=real_cfg, location=location).result()]
    return estimated, rows


def table_md(rows: list[dict]) -> str:
    if not rows:
        return "_Sem linhas._\n"
    cols = list(rows[0].keys())
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(out) + "\n"


def format_md(results: dict, when: str) -> str:
    parts = [f"# Diagnóstico das tabelas de origem\n\nGerado em {when} UTC.\n"]
    for title, (bytes_read, rows) in results.items():
        parts.append(f"## {title}\n\nBytes lidos: {bytes_read:,}\n\n{table_md(rows)}")
    return "\n".join(parts)


def main() -> None:
    s = load_settings()
    if not s.location:
        raise ConfigError("Defina GCP_LOCATION no .env (use US).")
    client = bigquery.Client(project=s.project_id)
    source = f"{s.source_project}.{s.source_dataset}"
    results = {}
    for title, sql in {**build_queries(source), **build_round2_queries(source)}.items():
        results[title] = run_query(client, sql, s.location, s.max_bytes_billed)
        print(f"OK: {title} ({results[title][0]:,} bytes)")
    when = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(format_md(results, when), encoding="utf-8")
    print(f"Relatório: {OUTPUT}")


if __name__ == "__main__":
    main()