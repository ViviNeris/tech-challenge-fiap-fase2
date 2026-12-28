"""Monta e publica alertas de falha no Pub/Sub."""

import re
from datetime import datetime, timezone

from google.api_core.exceptions import GoogleAPICallError
from google.auth.exceptions import GoogleAuthError
from google.cloud import pubsub_v1

from tc_alfabetizacao.config import Settings

MESSAGE_LIMIT = 1800
URL_PATTERN = re.compile(r"https?://\S+", re.IGNORECASE)


def build_message(title: str, run_id: str, details: list[str]) -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    message = "\n".join((
        title,
        f"Run ID: {run_id}",
        f"Data/hora UTC: {timestamp}",
        *details,
    ))
    message = URL_PATTERN.sub("[URL omitida]", message)
    return message if len(message) <= MESSAGE_LIMIT else message[:MESSAGE_LIMIT - 1] + "…"


def send_alert(settings: Settings, content: str) -> bool:
    try:
        publisher = pubsub_v1.PublisherClient()
        future = publisher.publish(
            settings.alert_topic_path, content.encode("utf-8"), tipo="falha_pipeline",
        )
        future.result(timeout=10)
    except (GoogleAPICallError, GoogleAuthError, TimeoutError) as exc:
        print(f"Alerta não enviado: {type(exc).__name__}.")
        return False
    return True


def alert_details(results: dict[str, str], rows: list[dict]) -> list[str]:
    # Import local: build.py importa este módulo para enviar o alerta.
    from tc_alfabetizacao.silver.build import pipeline_stages

    details = [f"{stage}: {result}" for stage, result in pipeline_stages(results)]
    failed = [
        row for row in rows
        if row["severidade"] == "bloqueante" and row["status"] == "reprovada"
    ]
    details.extend(
        f"regra bloqueante reprovada: {row['regra']} (valor {row['valor']})"
        for row in failed[:10]
    )
    if len(failed) > 10:
        details.append(f"… e mais {len(failed) - 10}")
    return details
