import json
from types import SimpleNamespace
from urllib.error import HTTPError

from tc_alfabetizacao.monitoring import alert


def test_build_message_truncates_and_omits_urls():
    webhook_url = "https://discord.com/api/webhooks/123/segredo"
    content = alert.build_message(
        "Falha no pipeline da Silver", "run-1",
        [f"Webhook: {webhook_url}", "x" * 2000],
    )
    assert len(content) == 1800
    assert content.endswith("…")
    assert webhook_url not in content
    assert "[URL omitida]" in content
    assert "Run ID: run-1" in content
    assert "Data/hora UTC:" in content


def test_send_alert_without_url_does_not_touch_network(monkeypatch, capsys):
    monkeypatch.setattr(
        alert.request, "urlopen", lambda *args, **kwargs: 1 / 0,
    )
    assert alert.send_alert(SimpleNamespace(alert_webhook_url=None), "teste") is False
    assert "ALERT_WEBHOOK_URL ausente" in capsys.readouterr().out


def test_send_alert_rejects_non_https_url(monkeypatch, capsys):
    webhook_url = "http://discord.com/api/webhooks/segredo"
    monkeypatch.setattr(
        alert.request, "urlopen", lambda *args, **kwargs: 1 / 0,
    )
    assert alert.send_alert(SimpleNamespace(alert_webhook_url=webhook_url), "teste") is False
    output = capsys.readouterr().out
    assert "HTTPS" in output
    assert webhook_url not in output


def test_send_alert_posts_json_with_user_agent_and_timeout(monkeypatch):
    calls = []

    class FakeResponse:
        status = 204

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

    def urlopen(request, timeout):
        calls.append((request, timeout))
        return FakeResponse()

    monkeypatch.setattr(alert.request, "urlopen", urlopen)
    settings = SimpleNamespace(alert_webhook_url="https://discord.com/api/webhooks/segredo")
    assert alert.send_alert(settings, "teste") is True
    request, timeout = calls[0]
    assert request.get_method() == "POST"
    assert json.loads(request.data) == {"content": "teste"}
    assert request.get_header("User-agent") == "tc-alfabetizacao-alert/1.0"
    assert request.get_header("Content-type") == "application/json"
    assert timeout == 10


def test_send_alert_http_error_hides_webhook_url(monkeypatch, capsys):
    webhook_url = "https://discord.com/api/webhooks/segredo"

    def urlopen(*args, **kwargs):
        raise HTTPError(webhook_url, 429, "rate limit", None, None)

    monkeypatch.setattr(alert.request, "urlopen", urlopen)
    assert alert.send_alert(SimpleNamespace(alert_webhook_url=webhook_url), "teste") is False
    output = capsys.readouterr().out
    assert "HTTPError" in output
    assert "429" in output
    assert webhook_url not in output


def test_send_alert_timeout_hides_webhook_url(monkeypatch, capsys):
    webhook_url = "https://discord.com/api/webhooks/segredo"

    def urlopen(*args, **kwargs):
        raise TimeoutError(webhook_url)

    monkeypatch.setattr(alert.request, "urlopen", urlopen)
    assert alert.send_alert(SimpleNamespace(alert_webhook_url=webhook_url), "teste") is False
    output = capsys.readouterr().out
    assert "TimeoutError" in output
    assert webhook_url not in output


def test_alert_details_lists_stages_and_limits_failed_rules():
    rows = [
        {"severidade": "bloqueante", "status": "reprovada", "regra": f"r{i}", "valor": i}
        for i in range(12)
    ]
    rows.append({"severidade": "informativa", "status": "reprovada", "regra": "ignore", "valor": 1})
    details = alert.alert_details({"portão do Bronze": "reprovada"}, rows)
    assert details[:5] == [
        "portão do Bronze: reprovada",
        "portão dos joins: não executada",
        "construção das candidatas: não executada",
        "portão da Silver: não executada",
        "promoção para a silver: não executada",
    ]
    assert len(details) == 16
    assert details[5] == "regra bloqueante reprovada: r0 (valor 0)"
    assert details[14] == "regra bloqueante reprovada: r9 (valor 9)"
    assert details[-1] == "… e mais 2"
