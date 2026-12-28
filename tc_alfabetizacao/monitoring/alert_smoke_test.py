"""Envia um alerta de teste e grava a evidência local."""

import sys
from datetime import datetime, timezone
from pathlib import Path

from tc_alfabetizacao.config import load_settings
from tc_alfabetizacao.monitoring.alert import build_message, send_alert
from tc_alfabetizacao.monitoring.run_log import new_run_id

OUTPUT = Path("evidence") / "alert_smoke_test.md"


def main() -> None:
    settings = load_settings()
    run_id = new_run_id()
    content = build_message("Teste de alerta: nenhum problema real", run_id, [])
    if not send_alert(settings, content):
        print("Falha no envio do alerta de teste.")
        sys.exit(1)

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    report = (
        "# Evidência: teste de alerta\n\n"
        f"canal: Pub/Sub (tópico {settings.alert_topic})\n\n"
        f"Data/hora UTC: {timestamp}\n\n"
        "## Texto enviado\n\n"
        f"{content}\n\n"
        "resultado: enviado\n"
    )
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(report, encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    main()
