"""Copia as chaves do diretório público de municípios para o staging."""

from datetime import datetime, timezone

from google.cloud import bigquery

from tc_alfabetizacao.bronze.load import check_counts, ensure_staging_dataset
from tc_alfabetizacao.config import Settings, load_settings
from tc_alfabetizacao.monitoring.run_log import new_run_id, track

TABLE = "diretorio_municipio"


def build_directory_query(source_id: str) -> str:
    return f"SELECT id_municipio, sigla_uf FROM `{source_id}`"


def copy_directory(bq_client, settings: Settings) -> tuple[int, int]:
    source_id = settings.directory_source_id
    target_id = settings.staging_table_id(TABLE)
    job_config = bigquery.QueryJobConfig(
        destination=target_id,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        maximum_bytes_billed=settings.max_bytes_billed,
    )
    bq_client.query(build_directory_query(source_id), job_config=job_config).result()

    count_config = bigquery.QueryJobConfig(
        maximum_bytes_billed=settings.max_bytes_billed,
    )
    count_sql = f"SELECT COUNT(*) AS n FROM `{source_id}`"
    rows_read = next(iter(bq_client.query(count_sql, job_config=count_config).result()))["n"]

    target = bq_client.get_table(target_id)
    rows_loaded = target.num_rows
    today = datetime.now(timezone.utc).date().isoformat()
    target.description = f"Cópia de {source_id} em {today}"
    bq_client.update_table(target, ["description"])
    return rows_read, rows_loaded


def main() -> None:
    settings = load_settings()
    client = bigquery.Client(project=settings.project_id, location=settings.location)
    ensure_staging_dataset(client, settings)
    run_id = new_run_id()
    with track(
        client, settings.runs_table_id, run_id,
        etapa="directory_to_bigquery", tabela=TABLE,
    ) as record:
        record.linhas_lidas, record.linhas_gravadas = copy_directory(client, settings)
        check_counts(TABLE, record.linhas_lidas, record.linhas_gravadas)
    print(f"{TABLE}: run_id={run_id}, linhas={record.linhas_gravadas}")


if __name__ == "__main__":
    main()
