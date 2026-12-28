"""Monta e envia alertas de falha sem expor o webhook."""

import json
import re
from datetime import datetime, timezone
from urllib import error, request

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
    url = settings.alert_webhook_url
    if not url:
        print("Alerta não configurado (ALERT_WEBHOOK_URL ausente).")
        return False
    if not url.startswith("https://"):
        print("Alerta não enviado: webhook deve usar HTTPS.")
        return False

    payload = json.dumps({"content": content}).encode("utf-8")
    alert_request = request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "tc-alfabetizacao-alert/1.0",
        },
        method="POST",
    )
    try:
        with request.urlopen(alert_request, timeout=10) as response:
            status = response.status
    except (error.URLError, TimeoutError) as exc:
        code = getattr(exc, "code", None)
        suffix = f" (HTTP {code})" if code is not None else ""
        print(f"Alerta não enviado: {type(exc).__name__}{suffix}.")
        return False
    if 200 <= status < 300:
        return True
    print(f"Alerta não enviado: HTTP {status}.")
    return False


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
