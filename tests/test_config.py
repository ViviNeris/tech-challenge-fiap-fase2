import pytest

from tc_alfabetizacao import config


@pytest.fixture(autouse=True)
def no_dotenv(monkeypatch):
    # Isola o teste do arquivo .env real
    monkeypatch.setattr(config, "load_dotenv", lambda *a, **k: None)


def test_fails_without_project_id(monkeypatch):
    monkeypatch.delenv("GCP_PROJECT_ID", raising=False)
    with pytest.raises(config.ConfigError):
        config.load_settings()


def test_reads_project_id_and_default_limit(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT_ID", "meu-projeto")
    monkeypatch.delenv("MAX_BYTES_BILLED", raising=False)
    s = config.load_settings()
    assert s.project_id == "meu-projeto"
    assert s.max_bytes_billed == 1_000_000_000


def test_runs_table_id_uses_defaults(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT_ID", "meu-projeto")
    for name in ("BQ_DATASET_MONITORING", "RUNS_TABLE"):
        monkeypatch.delenv(name, raising=False)
    assert config.load_settings().runs_table_id == "meu-projeto.monitoramento.execucoes"


def test_pubsub_names_use_defaults(no_dotenv, monkeypatch):
    monkeypatch.setenv("GCP_PROJECT_ID", "projeto-teste")
    settings = config.load_settings()
    assert settings.pubsub_topic == "eventos-uf"
    assert settings.pubsub_subscription == "eventos-uf-consumidor"


def test_quality_table_id_uses_default(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT_ID", "meu-projeto")
    monkeypatch.delenv("BQ_DATASET_MONITORING", raising=False)
    monkeypatch.delenv("QUALITY_TABLE", raising=False)
    settings = config.load_settings()
    assert settings.quality_table == "qualidade"
    assert settings.quality_table_id == "meu-projeto.monitoramento.qualidade"


def test_staging_table_id_uses_default(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT_ID", "meu-projeto")
    monkeypatch.delenv("DATASET_STAGING", raising=False)
    settings = config.load_settings()
    assert settings.dataset_staging == "staging"
    assert settings.staging_table_id("alunos") == "meu-projeto.staging.alunos"


def test_directory_source_id_uses_defaults(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT_ID", "meu-projeto")
    monkeypatch.delenv("DIRECTORY_DATASET", raising=False)
    monkeypatch.delenv("DIRECTORY_TABLE", raising=False)
    settings = config.load_settings()
    assert settings.directory_source_id == "basedosdados.br_bd_diretorios_brasil.municipio"


def test_silver_and_candidate_table_ids(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT_ID", "meu-projeto")
    monkeypatch.setenv("BQ_DATASET_SILVER", "silver_test")
    monkeypatch.setenv("DATASET_STAGING", "staging_test")
    settings = config.load_settings()
    assert settings.silver_table_id("alunos") == "meu-projeto.silver_test.alunos"
    assert settings.candidate_table_id("alunos") == "meu-projeto.staging_test.silver_alunos"


def test_alert_topic_uses_default_and_topic_path(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT_ID", "meu-projeto")
    monkeypatch.delenv("ALERT_PUBSUB_TOPIC", raising=False)
    settings = config.load_settings()
    assert settings.alert_topic == "alertas-pipeline"
    assert settings.alert_topic_path == "projects/meu-projeto/topics/alertas-pipeline"


def test_alert_topic_can_be_overridden(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT_ID", "meu-projeto")
    monkeypatch.setenv("ALERT_PUBSUB_TOPIC", "alertas-teste")
    settings = config.load_settings()
    assert settings.alert_topic == "alertas-teste"
    assert settings.alert_topic_path == "projects/meu-projeto/topics/alertas-teste"
