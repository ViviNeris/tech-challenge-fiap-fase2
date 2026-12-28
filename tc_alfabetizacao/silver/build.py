"""Valida Bronze e joins, constrói candidatas e promove a Silver."""

import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from google.cloud import bigquery

from tc_alfabetizacao.bronze.load import TABLES, check_counts
from tc_alfabetizacao.config import Settings, load_settings
from tc_alfabetizacao.monitoring.alert import alert_details, build_message, send_alert
from tc_alfabetizacao.monitoring.run_log import new_run_id, track
from tc_alfabetizacao.quality import bronze_rules, join_checks, silver_rules
from tc_alfabetizacao.quality.engine import QualityGateError, run_quality_gate
from tc_alfabetizacao.quality.run_bronze_checks import format_report
from tc_alfabetizacao.silver.promote import ensure_silver_dataset, promote_table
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


def build_candidates(client, settings: Settings, run_id: str) -> dict[str, str]:
    copies = {}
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
            copies[f"silver_{entity}"] = candidate.description
    return copies


def run_gate(client, settings: Settings, run_id: str, etapa: str, rules) -> bool:
    try:
        with track(
            client, settings.runs_table_id, run_id,
            etapa=etapa, tabela="staging",
        ):
            run_quality_gate(client, settings, run_id, rules)
    except QualityGateError:
        return False
    return True


def pipeline_stages(results: dict[str, str]) -> list[tuple[str, str]]:
    stages = (
        "portão do Bronze", "portão dos joins", "construção das candidatas",
        "portão da Silver", "promoção para a silver",
    )
    return [(stage, results.get(stage, "não executada")) for stage in stages]


def main() -> None:
    settings = load_settings()
    client = bigquery.Client(project=settings.project_id, location=settings.location)
    run_id = new_run_id()
    results: dict[str, str] = {}
    copies = {
        table: client.get_table(settings.staging_table_id(table)).description
        for table in (*TABLES, "diretorio_municipio")
    }
    failed = False
    current_stage = None
    completed = False
    try:
        current_stage = "portão do Bronze"
        approved = run_gate(
            client, settings, run_id, "quality_bronze", bronze_rules.build_rules(settings),
        )
        results["portão do Bronze"] = "aprovada" if approved else "reprovada"
        if approved:
            current_stage = "portão dos joins"
            approved = run_gate(
                client, settings, run_id, "quality_joins", join_checks.build_rules(settings),
            )
            results["portão dos joins"] = "aprovada" if approved else "reprovada"
        if approved:
            current_stage = "construção das candidatas"
            copies.update(build_candidates(client, settings, run_id))
            results["construção das candidatas"] = "concluída"
            current_stage = "portão da Silver"
            approved = run_gate(
                client, settings, run_id, "quality_silver", silver_rules.build_rules(settings),
            )
            results["portão da Silver"] = "aprovada" if approved else "reprovada"
        if approved:
            current_stage = "promoção para a silver"
            ensure_silver_dataset(client, settings)
            for entity, source in ENTITIES:
                bronze_run_id = bronze_run_id_of(client, settings, source)
                with track(
                    client, settings.runs_table_id, run_id,
                    etapa="silver_promote", tabela=entity,
                ) as record:
                    record.linhas_lidas, record.linhas_gravadas = promote_table(
                        client, settings, entity, bronze_run_id, run_id,
                    )
                    check_counts(entity, record.linhas_lidas, record.linhas_gravadas)
                copies[f"silver.{entity}"] = client.get_table(
                    settings.silver_table_id(entity)
                ).description
            results["promoção para a silver"] = "concluída"
        failed = not approved
        completed = True
    finally:
        if not completed and current_stage is not None and current_stage not in results:
            results[current_stage] = "interrompida por erro"
        for stage, result in pipeline_stages(results):
            print(f"{stage}: {result}")
        rows = sorted(
            (
                dict(row) for row in client.list_rows(settings.quality_table_id)
                if row["run_id"] == run_id
            ),
            key=lambda row: (row["tabela"], row["regra"]),
        )
        report = format_report(
            run_id, rows, copies, title="pipeline da Silver",
            stages=pipeline_stages(results),
        )
        output = Path("evidence") / f"silver_pipeline_{run_id}.md"
        output.parent.mkdir(exist_ok=True)
        output.write_text(report, encoding="utf-8")
        print(output)
        if failed or not completed:
            details = alert_details(results, rows) + [f"Relatório: {output}"]
            content = build_message("Falha no pipeline da Silver", run_id, details)
            sent = send_alert(settings, content)
            print("alerta enviado" if sent else "alerta NÃO enviado")

    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
