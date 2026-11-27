import pytest

from tc_alfabetizacao import config


@pytest.fixture(autouse=True)
def sem_dotenv(monkeypatch):
    # Isola o teste do arquivo .env real
    monkeypatch.setattr(config, "load_dotenv", lambda *a, **k: None)


def test_falha_sem_project_id(monkeypatch):
    monkeypatch.delenv("GCP_PROJECT_ID", raising=False)
    with pytest.raises(config.ConfigError):
        config.load_settings()


def test_le_project_id_e_limite_padrao(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT_ID", "meu-projeto")
    monkeypatch.delenv("MAX_BYTES_BILLED", raising=False)
    s = config.load_settings()
    assert s.project_id == "meu-projeto"
    assert s.max_bytes_billed == 1_000_000_000