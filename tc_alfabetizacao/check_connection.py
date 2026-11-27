"""Verifica ADC + BigQuery com um dry run. Não lê dados e não gera custo."""
from google.cloud import bigquery

from tc_alfabetizacao.config import load_settings


def main() -> None:
    s = load_settings()
    client = bigquery.Client(project=s.project_id)
    cfg = bigquery.QueryJobConfig(
        dry_run=True,
        use_query_cache=False,
        maximum_bytes_billed=s.max_bytes_billed,
    )
    job = client.query("SELECT 1 AS ok", job_config=cfg, location=s.location)
    print(f"Projeto: {client.project}")
    print(f"Dry run OK. Bytes estimados: {job.total_bytes_processed}")


if __name__ == "__main__":
    main()