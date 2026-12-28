"""Promove candidatas aprovadas do staging para o dataset Silver."""

from datetime import datetime, timezone

from google.cloud import bigquery

from tc_alfabetizacao.config import Settings


def ensure_silver_dataset(bq_client, settings: Settings) -> None:
    dataset = bigquery.Dataset(f"{settings.project_id}.{settings.dataset_silver}")
    dataset.location = settings.location
    bq_client.create_dataset(dataset, exists_ok=True)


def promote_table(
    bq_client, settings: Settings, entity: str, bronze_run_id: str,
    quality_run_id: str,
) -> tuple[int, int]:
    candidate_id = settings.candidate_table_id(entity)
    silver_id = settings.silver_table_id(entity)
    rows_read = bq_client.get_table(candidate_id).num_rows
    job_config = bigquery.CopyJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )
    bq_client.copy_table(candidate_id, silver_id, job_config=job_config).result()
    destination = bq_client.get_table(silver_id)
    destination.description = (
        f"Silver de {entity} (Bronze run_id={bronze_run_id}) promovida em "
        f"{datetime.now(timezone.utc).date().isoformat()} pelo run {quality_run_id}"
    )
    bq_client.update_table(destination, ["description"])
    return rows_read, destination.num_rows
