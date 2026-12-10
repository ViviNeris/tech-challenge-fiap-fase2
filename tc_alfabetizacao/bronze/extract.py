"""Extração batch: BigQuery -> Parquet no GCS (Bronze), uma pasta por run_id."""
import pyarrow.parquet as pq
from google.cloud import bigquery, storage

from tc_alfabetizacao.config import ConfigError, Settings, load_settings
from tc_alfabetizacao.monitoring.run_log import new_run_id, track

STAGE = "bronze_batch"
EXPECTED_TABLES = 7


def build_prefix(table: str, run_id: str) -> str:
    return f"bronze/{table}/run_id={run_id}/"


def build_destination_uri(bucket: str, table: str, run_id: str) -> str:
    return f"gs://{bucket}/{build_prefix(table, run_id)}part-*.parquet"


def list_source_tables(bq, s: Settings) -> list:
    tables = sorted(
        t.table_id for t in bq.list_tables(f"{s.source_project}.{s.source_dataset}")
    )
    if len(tables) != EXPECTED_TABLES:
        raise RuntimeError(
            f"Esperadas {EXPECTED_TABLES} tabelas na fonte, encontradas {len(tables)}: "
            f"{tables}. A fonte mudou? Revise antes de carregar."
        )
    return tables


def ensure_destination_empty(gcs, bucket: str, prefix: str) -> None:
    """Bronze é imutável: nunca grava numa pasta que já tem arquivos."""
    if any(True for _ in gcs.list_blobs(bucket, prefix=prefix, max_results=1)):
        raise FileExistsError(f"Destino já existe: gs://{bucket}/{prefix}")


def extract_table(bq, gcs, s: Settings, table: str, run_id: str, rec) -> None:
    source = f"{s.source_project}.{s.source_dataset}.{table}"
    prefix = build_prefix(table, run_id)
    ensure_destination_empty(gcs, s.bucket, prefix)

    rec.linhas_lidas = bq.get_table(source).num_rows
    job_config = bigquery.ExtractJobConfig(
        destination_format=bigquery.DestinationFormat.PARQUET,
        compression=bigquery.Compression.SNAPPY,
    )
    bq.extract_table(
        source,
        build_destination_uri(s.bucket, table, run_id),
        job_config=job_config,
        location=s.location,
    ).result()

    blobs = list(gcs.list_blobs(s.bucket, prefix=prefix))
    rec.bytes_gravados = sum(b.size for b in blobs)
    rows = 0
    for blob in blobs:
        with blob.open("rb") as f:
            rows += pq.ParquetFile(f).metadata.num_rows
    rec.linhas_gravadas = rows

    if rec.linhas_gravadas != rec.linhas_lidas:
        raise ValueError(
            f"{table}: lidas={rec.linhas_lidas} gravadas={rec.linhas_gravadas}"
        )


def run_extraction(bq, gcs, s: Settings, run_id: str) -> list:
    tables = list_source_tables(bq, s)
    for table in tables:
        with track(bq, s.runs_table_id, run_id, STAGE, table) as rec:
            extract_table(bq, gcs, s, table, run_id, rec)
    return tables


def main() -> None:
    s = load_settings()
    if not s.bucket:
        raise ConfigError("GCS_BUCKET ausente. Veja o arquivo .env.example")
    bq = bigquery.Client(project=s.project_id, location=s.location)
    gcs = storage.Client(project=s.project_id)
    run_id = new_run_id()
    print(f"run_id: {run_id}")
    tables = run_extraction(bq, gcs, s, run_id)
    print(f"Concluído: {len(tables)} tabelas em gs://{s.bucket}/bronze/*/run_id={run_id}/")


if __name__ == "__main__":
    main()