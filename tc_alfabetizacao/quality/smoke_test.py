"""Teste real do motor de qualidade com consultas sobre dados inline."""

from pathlib import Path

from google.cloud import bigquery

from tc_alfabetizacao.config import load_settings
from tc_alfabetizacao.monitoring.run_log import new_run_id, track
from tc_alfabetizacao.quality.engine import QualityGateError, Rule, run_quality_gate

OUTPUT = Path("evidence") / "quality_engine_smoke_test.md"

RULES = [
    Rule(
        name="nulos_inline",
        severity="bloqueante",
        table="dados_inline",
        description="Não deve haver valores nulos.",
        sql="SELECT COUNT(*) AS valor FROM UNNEST([1, 2, 3]) AS x WHERE x IS NULL",
        operator="<=",
        limit=0,
    ),
    Rule(
        name="duplicados_inline",
        severity="informativa",
        table="dados_inline",
        description="Conta ocorrências do valor 1.",
        sql="SELECT COUNT(*) AS valor FROM UNNEST([1, 1, 2]) AS x WHERE x = 1",
        operator="<=",
        limit=0,
    ),
    Rule(
        name="proporcao_inline",
        severity="bloqueante",
        table="dados_inline",
        description="Proporção mínima esperada.",
        sql="SELECT 0.25 AS valor",
        operator=">=",
        limit=0.99,
    ),
]


def main() -> None:
    settings = load_settings()
    client = bigquery.Client(project=settings.project_id, location=settings.location)
    run_id = new_run_id()

    try:
        with track(
            client, settings.runs_table_id, run_id, etapa="quality_smoke_test", tabela="qualidade"
        ):
            run_quality_gate(client, settings, run_id, RULES)
    except QualityGateError:
        pass  # falha bloqueante intencional; track já registrou a falha
    else:
        raise AssertionError("O portão de qualidade deveria reprovar a regra bloqueante.")

    rows = [
        dict(row)
        for row in client.list_rows(settings.quality_table_id)
        if row["run_id"] == run_id
    ]
    expected = {
        "nulos_inline": ("bloqueante", "aprovada"),
        "duplicados_inline": ("informativa", "reprovada"),
        "proporcao_inline": ("bloqueante", "reprovada"),
    }
    actual = {row["regra"]: (row["severidade"], row["status"]) for row in rows}
    if len(rows) != 3 or actual != expected:
        raise AssertionError(f"Resultados inesperados para {run_id}: {actual}")

    lines = [
        "# Evidência: motor de qualidade (teste real)",
        "",
        f"Tabela: `{settings.quality_table_id}`",
        f"Run ID: `{run_id}`",
        "",
        "| regra | severidade | valor | operador | limite | status | erro |",
        "|---|---|---:|:---:|---:|---|---|",
    ]
    for rule in RULES:
        row = next(row for row in rows if row["regra"] == rule.name)
        lines.append(
            f"| {row['regra']} | {row['severidade']} | {row['valor']} | "
            f"{row['operador']} | {row['limite']} | {row['status']} | {row['erro'] or ''} |"
        )
    lines += [
        "",
        "A falha bloqueante é proposital; o diário de execuções registra uma linha de falha "
        "para a etapa `quality_smoke_test`.",
    ]
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
