"""Publica eventos simulados de UF no Pub/Sub."""

import json

from google.cloud import bigquery, pubsub_v1, storage

from tc_alfabetizacao.config import ConfigError, load_settings
from tc_alfabetizacao.monitoring.run_log import new_run_id, track
from tc_alfabetizacao.streaming.simulator import generate_events, latest_uf_run, load_uf_rows


def publish_events(publisher, topic_path, events):
    futures = [
        publisher.publish(topic_path, json.dumps(event, ensure_ascii=False).encode("utf-8"))
        for event in events
    ]
    for future in futures:
        future.result()
    return len(futures)


def main():
    settings = load_settings()
    if not settings.bucket:
        raise ConfigError("GCS_BUCKET ausente. Veja o arquivo .env.example")

    bq = bigquery.Client(project=settings.project_id, location=settings.location)
    gcs = storage.Client(project=settings.project_id)
    publisher = pubsub_v1.PublisherClient()
    topic_path = publisher.topic_path(settings.project_id, settings.pubsub_topic)
    run_id = new_run_id()

    with track(bq, settings.runs_table_id, run_id, "streaming_publish", "eventos_uf") as rec:
        uf_run_id = latest_uf_run(gcs, settings.bucket)
        rows = load_uf_rows(gcs, settings.bucket, uf_run_id)
        stream = generate_events(rows)
        rec.linhas_lidas = len(stream)
        rec.linhas_gravadas = publish_events(
            publisher, topic_path, (event for event, _label in stream)
        )
        print(f"Publicados: {rec.linhas_gravadas}")


if __name__ == "__main__":
    main()
