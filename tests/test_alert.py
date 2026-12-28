from types import SimpleNamespace

import pytest
from google.api_core.exceptions import GoogleAPICallError
from google.auth.exceptions import GoogleAuthError

from tc_alfabetizacao.monitoring import alert


def test_build_message_truncates_and_omits_urls():
    sensitive_url = "https://example.invalid/token/segredo"
    content = alert.build_message(
        "Falha no pipeline da Silver", "run-1",
        [f"URL: {sensitive_url}", "x" * 2000],
    )
    assert len(content) == 1800
    assert content.endswith("…")
    assert sensitive_url not in content
    assert "[URL omitida]" in content
    assert "Run ID: run-1" in content
    assert "Data/hora UTC:" in content


def test_send_alert_publishes_utf8_content_with_attributes(monkeypatch):
    calls = []

    class FakeFuture:
        def result(self, timeout):
            calls.append(("result", timeout))
            return "message-id"

    class FakePublisher:
        def publish(self, topic_path, data, **attributes):
            calls.append(("publish", topic_path, data, attributes))
            return FakeFuture()

    monkeypatch.setattr(alert.pubsub_v1, "PublisherClient", FakePublisher)
    settings = SimpleNamespace(alert_topic_path="projects/projeto-teste/topics/alertas-pipeline")
    assert alert.send_alert(settings, "falha: município") is True
    assert calls == [
        ("publish", settings.alert_topic_path, "falha: município".encode("utf-8"),
         {"tipo": "falha_pipeline"}),
        ("result", 10),
    ]


@pytest.mark.parametrize(
    ("failure", "error_name"),
    [
        (GoogleAPICallError("projects/projeto-secreto"), "GoogleAPICallError"),
        (GoogleAuthError("projects/projeto-secreto"), "GoogleAuthError"),
        (TimeoutError("projects/projeto-secreto"), "TimeoutError"),
    ],
)
def test_send_alert_failure_does_not_raise_or_expose_project(
    monkeypatch, capsys, failure, error_name,
):
    class FakeFuture:
        def result(self, timeout):
            raise failure

    class FakePublisher:
        def publish(self, topic_path, data, **attributes):
            return FakeFuture()

    monkeypatch.setattr(alert.pubsub_v1, "PublisherClient", FakePublisher)
    settings = SimpleNamespace(alert_topic_path="projects/projeto-secreto/topics/alertas-pipeline")
    assert alert.send_alert(settings, "falha") is False
    output = capsys.readouterr().out
    assert output == f"Alerta não enviado: {error_name}.\n"
    assert "projeto-secreto" not in output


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
