"""Constrói e valida candidatas da Silver sem escrever no dataset Silver."""

import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from google.cloud import bigquery

from tc_alfabetizacao.config import Settings, load_settings
from tc_alfabetizacao.monitoring.run_log import new_run_id, track
from tc_alfabetizacao.quality.engine import QualityGateError, run_quality_gate
from tc_alfabetizacao.quality.run_bronze_checks import format_report
from tc_alfabetizacao.quality.silver_rules import build_rules
from tc_alfabetizacao.silver.transform import build_sql

ENTITIES = (
    ("alunos", "alunos"),
    ("indicador_uf", "uf"),
    ("indicador_municipio", "municipio"),
    ("metas_uf", "meta_alfabetizacao_uf"),
    ("metas_municipio", "meta_alfabetizacao_municipio"),
    ("metas_brasil", "meta_alfabetizacao_brasil"),
)
BRONZE_RUN_PATTERN = re.compile(r"Cópia do Bronze run_id=(\d{8}T\d{6}Z)\b")


def bronze_run_id_of(bq_client, settings: Settings, source_table: str) -> str:
    description = bq_client.get_table(settings.staging_table_id(source_table)).description or ""
    match = BRONZE_RUN_PATTERN.search(description)
    if match is None:
        raise ValueError(f"{source_table}: descrição sem run_id válido do Bronze.")
    return match.group(1)


def estimate_bytes(bq_client, sql: str, settings: Settings | None = None) -> int:
    job_config = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
    job = bq_client.query(sql, job_config=job_config)
    estimated = job.total_bytes_processed
    if estimated is None:
        raise ValueError("O dry run não retornou uma estimativa de bytes.")
    if settings is not None and estimated > settings.max_bytes_billed:
        raise ValueError(
            f"Estimativa de {estimated} bytes supera o teto de "
            f"{settings.max_bytes_billed} bytes."
        )
    return estimated


def main() -> None:
    settings = load_settings()
    client = bigquery.Client(project=settings.project_id, location=settings.location)
    run_id = new_run_id()
    for entity, source in ENTITIES:
        bronze_run_id = bronze_run_id_of(client, settings, source)
        sql = build_sql(settings, entity, bronze_run_id)
        estimated = estimate_bytes(client, sql, settings)
        print(f"silver_{entity}: estimativa={estimated} bytes")
        candidate_id = settings.candidate_table_id(entity)
        with track(
            client, settings.runs_table_id, run_id,
            etapa="silver_build", tabela=f"silver_{entity}",
        ) as record:
            record.linhas_lidas = client.get_table(settings.staging_table_id(source)).num_rows
            job_config = bigquery.QueryJobConfig(
                maximum_bytes_billed=settings.max_bytes_billed,
            )
            client.query(sql, job_config=job_config).result()
            candidate = client.get_table(candidate_id)
            record.linhas_gravadas = candidate.num_rows
            today = datetime.now(timezone.utc).date().isoformat()
            candidate.description = (
                f"Candidata Silver de {source} (Bronze run_id={bronze_run_id}) em {today}"
            )
            client.update_table(candidate, ["description"])

    failed = False
    try:
        with track(
            client, settings.runs_table_id, run_id,
            etapa="quality_silver", tabela="staging",
        ):
            run_quality_gate(client, settings, run_id, build_rules(settings))
    except QualityGateError:
        failed = True

    rows = [
        dict(row) for row in client.list_rows(settings.quality_table_id)
        if row["run_id"] == run_id
    ]
    copies = {
        f"silver_{entity}": client.get_table(settings.candidate_table_id(entity)).description
        for entity, _ in ENTITIES
    }
    report = format_report(
        run_id, rows, copies, title="qualidade das candidatas da Silver"
    )
    output = Path("evidence") / f"silver_candidates_{run_id}.md"
    output.parent.mkdir(exist_ok=True)
    output.write_text(report, encoding="utf-8")
    print(output)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
