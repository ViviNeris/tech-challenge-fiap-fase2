"""Relatório de evidência de uma execução do consumidor de eventos."""

import argparse
from collections import Counter
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import pandas as pd
from google.cloud import bigquery, storage

from tc_alfabetizacao.config import ConfigError, load_settings

STAGE = "streaming_consume"
TABLE = "eventos_uf"
SEGMENTS = ("production_to_pubsub", "pubsub_to_ingestion", "total")


def latency_stats(rows) -> dict:
    """Resume, em segundos, as três latências dos eventos aceitos."""
    values = {segment: [] for segment in SEGMENTS}
    for row in rows:
        produced_at = datetime.fromisoformat(row["produced_at"].replace("Z", "+00:00"))
        publish_time = row["publish_time"]
        ingested_at = row["ingested_at"]
        values["production_to_pubsub"].append((publish_time - produced_at).total_seconds())
        values["pubsub_to_ingestion"].append((ingested_at - publish_time).total_seconds())
        values["total"].append((ingested_at - produced_at).total_seconds())

    return {
        segment: {
            "min": min(samples) if samples else None,
            "mean": sum(samples) / len(samples) if samples else None,
            "max": max(samples) if samples else None,
        }
        for segment, samples in values.items()
    }


def derive_duplicates(rows_read, accepted, rejected) -> int:
    duplicates = rows_read - accepted - rejected
    if duplicates < 0:
        raise ValueError("Contagens inconsistentes: duplicadas negativas.")
    return duplicates


def format_report(run_id, diary_row, accepted_rows, rejected_rows, table_id) -> str:
    """Monta o relatório a partir do diário e dos dados desta execução."""
    received = diary_row["linhas_lidas"]
    accepted = diary_row["linhas_gravadas"]
    rejected = len(rejected_rows)
    duplicates = derive_duplicates(received, accepted, rejected)
    started_at = diary_row["inicio"].astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    stats = latency_stats(accepted_rows)
    origins = Counter(row["origem"] for row in accepted_rows)
    reasons = Counter(row["motivo"] for row in rejected_rows)

    def seconds(value):
        return "—" if value is None else f"{value:.3f}"

    lines = [
        f"# Evidência: consumo de eventos `{run_id}`",
        "",
        f"Data/hora da execução: {started_at}.",
        f"Fonte das contagens de recebidas e aceitas: `{table_id}` (diário de execuções).",
        "",
        "## Contagens",
        "",
        "| recebidas (linhas lidas) | aceitas (linhas gravadas) | rejeitadas | duplicadas | status |",
        "|---:|---:|---:|---:|---|",
        f"| {received} | {accepted} | {rejected} | {duplicates} | {diary_row['status']} |",
        "",
        "## Latência",
        "",
        "| trecho | mínimo (s) | média (s) | máximo (s) |",
        "|---|---:|---:|---:|",
    ]
    for label, segment in (
        ("produção → Pub/Sub", "production_to_pubsub"),
        ("Pub/Sub → ingestão", "pubsub_to_ingestion"),
        ("total: produção → ingestão", "total"),
    ):
        values = stats[segment]
        lines.append(
            f"| {label} | {seconds(values['min'])} | {seconds(values['mean'])} | "
            f"{seconds(values['max'])} |"
        )
    positive_latency = stats["total"]["min"]
    different = "sem eventos aceitos" if positive_latency is None else (
        "sim" if positive_latency > 0 else "não"
    )
    lines += [
        "",
        f"Carimbos `produced_at` e `ingested_at` diferentes (latência total maior que zero): **{different}**.",
        "",
        "## Aceitos por origem",
        "",
        "| origem | eventos |",
        "|---|---:|",
    ]
    lines += [f"| {origin} | {count} |" for origin, count in sorted(origins.items())]
    lines += [
        "",
        "## Rejeitados por motivo",
        "",
        "| motivo | eventos |",
        "|---|---:|",
    ]
    lines += [f"| {reason} | {count} |" for reason, count in sorted(reasons.items())]
    lines += [
        "",
        "## Como ler",
        "",
        "A latência total inclui o tempo entre a publicação e o início do consumidor (o consumo é em lotes, disparado manualmente), a preparação do consumidor (ler UFs válidas e event_id conhecidos no GCS) e a espera de até 5 s para confirmar que a fila esvaziou.",
        "Todos os eventos de um lote recebem o mesmo `ingested_at`; por isso mínimo, média e máximo ficam quase iguais.",
        "O consumo ocorre em lotes (batch de mensagens), não de forma contínua.",
        "O Pub/Sub entrega ao menos uma vez; a idempotência por `event_id` evita gravar o mesmo evento novamente.",
        "Quando uma execução repete eventos já conhecidos, eles contam como duplicadas e não são gravados de novo na Bronze.",
        
   ]
    return "\n".join(lines) + "\n"


def load_parquet_rows(gcs, bucket, prefix) -> list[dict]:
    """Lê todos os arquivos Parquet do prefixo; prefixo ausente é vazio."""
    rows = []
    for blob in gcs.list_blobs(bucket, prefix=prefix):
        if blob.name.endswith(".parquet"):
            rows.extend(pd.read_parquet(BytesIO(blob.download_as_bytes())).to_dict("records"))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera relatório de uma execução do consumidor.")
    parser.add_argument("--run-id", help="ID da execução; padrão: a mais recente")
    args = parser.parse_args()

    settings = load_settings()
    if not settings.bucket:
        raise ConfigError("GCS_BUCKET ausente. Veja o arquivo .env.example")
    bq = bigquery.Client(project=settings.project_id, location=settings.location)
    gcs = storage.Client(project=settings.project_id)
    diary = [
        dict(row) for row in bq.list_rows(settings.runs_table_id)
        if row["etapa"] == STAGE and row["tabela"] == TABLE
    ]
    matching = [row for row in diary if row["run_id"] == args.run_id] if args.run_id else diary
    if not matching:
        raise ValueError("Nenhuma execução do consumidor encontrada no diário.")
    run = max(matching, key=lambda row: row["inicio"])
    run_id = run["run_id"]
    accepted_rows = load_parquet_rows(
        gcs, settings.bucket, f"bronze/eventos_uf/run_id={run_id}/"
    )
    rejected_rows = load_parquet_rows(
        gcs, settings.bucket, f"bronze/eventos_uf_rejeitados/run_id={run_id}/"
    )
    report = format_report(run_id, run, accepted_rows, rejected_rows, settings.runs_table_id)
    output = Path("evidence") / f"streaming_run_{run_id}.md"
    output.parent.mkdir(exist_ok=True)
    output.write_text(report, encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
