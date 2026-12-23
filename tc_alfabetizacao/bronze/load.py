"""Carrega a versão mais recente de cada tabela Bronze no BigQuery staging."""

import pyarrow.parquet as pq
from google.cloud import bigquery, storage

from tc_alfabetizacao.config import ConfigError, Settings, load_settings
from tc_alfabetizacao.monitoring.run_log import track

TABLES = (
    "alunos",
    "dicionario",
    "meta_alfabetizacao_brasil",
    "meta_alfabetizacao_municipio",
    "meta_alfabetizacao_uf",
    "municipio",
    "uf",
)


class RowCountMismatchError(ValueError):
    """As contagens do Parquet e da tabela carregada diferem."""


def latest_run_id(storage_client, bucket: str, table: str) -> str:
    prefix = f"bronze/{table}/"
    run_ids = set()
    for blob in storage_client.list_blobs(bucket, prefix=prefix):
        run_folder = blob.name.removeprefix(prefix).split("/", 1)[0]
        if run_folder.startswith("run_id=") and run_folder != "run_id=":
            run_ids.add(run_folder.removeprefix("run_id="))
    if not run_ids:
        raise ValueError(f"Nenhuma execução Bronze encontrada para {table} em gs://{bucket}/{prefix}")
    return max(run_ids)


def count_parquet_rows(storage_client, bucket: str, table: str, run_id: str) -> int:
    prefix = f"bronze/{table}/run_id={run_id}/"
    total = 0
    for blob in storage_client.list_blobs(bucket, prefix=prefix):
        if blob.name.endswith(".parquet"):
            with blob.open("rb") as source:
                total += pq.read_metadata(source).num_rows
    return total


def check_counts(table: str, rows_read: int, rows_loaded: int) -> None:
    if rows_read != rows_loaded:
        raise RowCountMismatchError(
            f"{table}: linhas lidas do Bronze ({rows_read}) diferem das "
            f"linhas carregadas no BigQuery ({rows_loaded})."
        )


def load_table(bq_client, storage_client, settings: Settings, table: str) -> tuple[str, int, int]:
    run_id = latest_run_id(storage_client, settings.bucket, table)
    rows_read = count_parquet_rows(storage_client, settings.bucket, table, run_id)
    uri = f"gs://{settings.bucket}/bronze/{table}/run_id={run_id}/*.parquet"
    table_id = settings.staging_table_id(table)
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.PARQUET,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )
    bq_client.load_table_from_uri(uri, table_id, job_config=job_config).result()
    destination = bq_client.get_table(table_id)
    rows_loaded = destination.num_rows
    destination.description = f"Cópia do Bronze run_id={run_id}"
    bq_client.update_table(destination, ["description"])
    return run_id, rows_read, rows_loaded


def ensure_staging_dataset(bq_client, settings: Settings) -> None:
    dataset = bigquery.Dataset(f"{settings.project_id}.{settings.dataset_staging}")
    dataset.location = settings.location
    dataset.default_table_expiration_ms = 7 * 24 * 60 * 60 * 1000
    bq_client.create_dataset(dataset, exists_ok=True)


def main() -> None:
    settings = load_settings()
    if not settings.bucket:
        raise ConfigError("GCS_BUCKET ausente. Veja o arquivo .env.example")
    bq_client = bigquery.Client(project=settings.project_id, location=settings.location)
    storage_client = storage.Client(project=settings.project_id)
    ensure_staging_dataset(bq_client, settings)
    for table in TABLES:
        run_id = latest_run_id(storage_client, settings.bucket, table)
        with track(
            bq_client, settings.runs_table_id, run_id,
            etapa="bronze_to_bigquery", tabela=table,
        ) as record:
            loaded_run_id, record.linhas_lidas, record.linhas_gravadas = load_table(
                bq_client, storage_client, settings, table
            )
            if loaded_run_id != run_id:
                raise ValueError(f"{table}: a execução Bronze mudou durante a carga.")
            check_counts(table, record.linhas_lidas, record.linhas_gravadas)
        print(f"{table}: run_id={run_id}, linhas={record.linhas_gravadas}")


if __name__ == "__main__":
    main()
