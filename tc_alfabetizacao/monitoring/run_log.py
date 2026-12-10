"""Diário de execuções: uma linha por tabela e por execução, só acréscimo."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Optional

from google.cloud import bigquery

SCHEMA = [
    bigquery.SchemaField("run_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("etapa", "STRING"),
    bigquery.SchemaField("tabela", "STRING"),
    bigquery.SchemaField("inicio", "TIMESTAMP"),
    bigquery.SchemaField("fim", "TIMESTAMP"),
    bigquery.SchemaField("duracao_s", "FLOAT"),
    bigquery.SchemaField("linhas_lidas", "INTEGER"),
    bigquery.SchemaField("linhas_gravadas", "INTEGER"),
    bigquery.SchemaField("bytes_gravados", "INTEGER"),
    bigquery.SchemaField("status", "STRING"),
    bigquery.SchemaField("erro", "STRING"),
]


@dataclass
class RunRecord:
    run_id: str
    etapa: str
    tabela: str
    inicio: datetime
    fim: Optional[datetime] = None
    duracao_s: Optional[float] = None
    linhas_lidas: Optional[int] = None
    linhas_gravadas: Optional[int] = None
    bytes_gravados: Optional[int] = None
    status: Optional[str] = None
    erro: Optional[str] = None


def new_run_id(now: Optional[datetime] = None) -> str:
    now = now or datetime.now(timezone.utc)
    return now.strftime("%Y%m%dT%H%M%SZ")


def log_run(client, table_id: str, record: RunRecord) -> None:
    """Acrescenta uma linha por load job (gratuito, nunca sobrescreve)."""
    row = {
        k: (v.isoformat() if isinstance(v, datetime) else v)
        for k, v in asdict(record).items()
    }
    job_config = bigquery.LoadJobConfig(
        schema=SCHEMA,
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
        create_disposition=bigquery.CreateDisposition.CREATE_IF_NEEDED,
    )
    client.load_table_from_json([row], table_id, job_config=job_config).result()


@contextmanager
def track(client, table_id: str, run_id: str, etapa: str, tabela: str):
    """Mede a execução e grava a linha no fim, com sucesso ou falha."""
    record = RunRecord(
        run_id=run_id, etapa=etapa, tabela=tabela, inicio=datetime.now(timezone.utc)
    )
    try:
        yield record
        record.status = "sucesso"
    except Exception as exc:
        record.status = "falha"
        record.erro = str(exc)[:500]
        raise  # registra e propaga: nunca engole o erro
    finally:
        record.fim = datetime.now(timezone.utc)
        record.duracao_s = (record.fim - record.inicio).total_seconds()
        log_run(client, table_id, record)