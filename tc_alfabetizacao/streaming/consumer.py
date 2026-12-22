"""Consome eventos do Pub/Sub e grava aceitos e rejeitados na Bronze."""

import json
from datetime import datetime, timezone
from io import BytesIO

import pandas as pd
import pyarrow.parquet as pq
from google.api_core.exceptions import DeadlineExceeded
from google.cloud import bigquery, pubsub_v1, storage

from tc_alfabetizacao.bronze.extract import ensure_destination_empty
from tc_alfabetizacao.config import ConfigError, load_settings
from tc_alfabetizacao.monitoring.run_log import new_run_id, track
from tc_alfabetizacao.streaming.simulator import latest_uf_run, load_uf_rows
from tc_alfabetizacao.streaming.validator import validate_event


def classify_messages(raw_messages, valid_ufs, known_event_ids, ingested_at):
    """Classifica mensagens em ordem e devolve também todos os ack_ids."""
    accepted, rejected, duplicates, ack_ids = [], [], [], []
    seen_event_ids = set(known_event_ids)

    for raw in raw_messages:
        ack_ids.append(raw["ack_id"])
        payload = raw["data"].decode("utf-8", errors="replace")
        try:
            event = json.loads(raw["data"].decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            reason = "json inválido"
        else:
            reason = validate_event(event, valid_ufs)

        if reason is not None:
            rejected.append({
                "payload": payload,
                "motivo": reason,
                "publish_time": raw["publish_time"],
                "ingested_at": ingested_at,
            })
        elif event["event_id"] in seen_event_ids:
            duplicates.append(event["event_id"])
        else:
            seen_event_ids.add(event["event_id"])
            accepted.append({
                **event,
                "publish_time": raw["publish_time"],
                "ingested_at": ingested_at,
            })

    return accepted, rejected, duplicates, ack_ids


def load_known_event_ids(storage_client, bucket):
    """Lê somente event_id dos arquivos Parquet de eventos já ingeridos."""
    event_ids = set()
    for blob in storage_client.list_blobs(bucket, prefix="bronze/eventos_uf/"):
        if blob.name.endswith(".parquet"):
            table = pq.read_table(BytesIO(blob.download_as_bytes()), columns=["event_id"])
            event_ids.update(table.column("event_id").to_pylist())
    return event_ids


def pull_all(subscriber, subscription_path, batch_size=50):
    """Busca lotes síncronos até o Pub/Sub não devolver mensagens."""
    messages = []
    while True:
        try:
            response = subscriber.pull(
                request={"subscription": subscription_path, "max_messages": batch_size},
                timeout=5,
            )
        except DeadlineExceeded:
            break
        if not response.received_messages:
            break
        for received in response.received_messages:
            messages.append({
                "data": received.message.data,
                "publish_time": received.message.publish_time,
                "ack_id": received.ack_id,
            })
    return messages


def write_parquet(storage_client, bucket, prefix, rows):
    """Grava um único arquivo, mantendo a pasta Bronze imutável."""
    if not rows:
        return
    prefix = prefix.rstrip("/") + "/"
    ensure_destination_empty(storage_client, bucket, prefix)
    buffer = BytesIO()
    pd.DataFrame(rows).to_parquet(buffer, index=False)
    buffer.seek(0)
    storage_client.bucket(bucket).blob(f"{prefix}part-0.parquet").upload_from_file(
        buffer, content_type="application/octet-stream"
    )


def main():
    settings = load_settings()
    if not settings.bucket:
        raise ConfigError("GCS_BUCKET ausente. Veja o arquivo .env.example")

    bq = bigquery.Client(project=settings.project_id, location=settings.location)
    gcs = storage.Client(project=settings.project_id)
    subscriber = pubsub_v1.SubscriberClient()
    subscription_path = subscriber.subscription_path(
        settings.project_id, settings.pubsub_subscription
    )
    run_id = new_run_id()

    with track(bq, settings.runs_table_id, run_id, "streaming_consume", "eventos_uf") as rec:
        uf_run_id = latest_uf_run(gcs, settings.bucket)
        valid_ufs = set(load_uf_rows(gcs, settings.bucket, uf_run_id)["sigla_uf"].dropna())
        known_event_ids = load_known_event_ids(gcs, settings.bucket)
        raw_messages = pull_all(subscriber, subscription_path)
        ingested_at = datetime.now(timezone.utc)
        accepted, rejected, duplicates, ack_ids = classify_messages(
            raw_messages, valid_ufs, known_event_ids, ingested_at
        )
        rec.linhas_lidas = len(raw_messages)
        write_parquet(gcs, settings.bucket, f"bronze/eventos_uf/run_id={run_id}/", accepted)
        write_parquet(
            gcs, settings.bucket, f"bronze/eventos_uf_rejeitados/run_id={run_id}/", rejected
        )
        rec.linhas_gravadas = len(accepted)
        if ack_ids:
            subscriber.acknowledge(
                request={"subscription": subscription_path, "ack_ids": ack_ids}
            )
        print(
            f"Recebidas: {len(raw_messages)}; aceitas: {len(accepted)}; "
            f"rejeitadas: {len(rejected)}; duplicadas: {len(duplicates)}"
        )


if __name__ == "__main__":
    main()
