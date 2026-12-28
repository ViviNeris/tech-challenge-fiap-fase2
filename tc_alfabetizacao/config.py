"""Configuração central: tudo vem do ambiente (.env). Nenhum ID fixo no código."""
import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv


class ConfigError(RuntimeError):
    """Variável de ambiente obrigatória ausente."""


def _require(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ConfigError(
            f"Variável de ambiente obrigatória ausente: {name}. Veja o arquivo .env.example"
        )
    return value


@dataclass(frozen=True)
class Settings:
    project_id: str
    location: Optional[str]
    bucket: Optional[str]
    max_bytes_billed: int
    source_project: str
    source_dataset: str
    dataset_silver: str
    dataset_gold: str
    dataset_monitoring: str
    runs_table: str
    pubsub_topic: str = "eventos-uf"
    pubsub_subscription: str = "eventos-uf-consumidor"
    quality_table: str = "qualidade"
    dataset_staging: str = "staging"
    directory_dataset: str = "br_bd_diretorios_brasil"
    directory_table: str = "municipio"
    alert_topic: str = "alertas-pipeline"

    @property
    def runs_table_id(self) -> str:
        return f"{self.project_id}.{self.dataset_monitoring}.{self.runs_table}"

    @property
    def quality_table_id(self) -> str:
        return f"{self.project_id}.{self.dataset_monitoring}.{self.quality_table}"

    def staging_table_id(self, table: str) -> str:
        return f"{self.project_id}.{self.dataset_staging}.{table}"

    def silver_table_id(self, table: str) -> str:
        return f"{self.project_id}.{self.dataset_silver}.{table}"

    def candidate_table_id(self, table: str) -> str:
        return self.staging_table_id(f"silver_{table}")

    @property
    def directory_source_id(self) -> str:
        return f"{self.source_project}.{self.directory_dataset}.{self.directory_table}"

    @property
    def alert_topic_path(self) -> str:
        return f"projects/{self.project_id}/topics/{self.alert_topic}"


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        project_id=_require("GCP_PROJECT_ID"),
        location=os.getenv("GCP_LOCATION") or None,
        bucket=os.getenv("GCS_BUCKET") or None,
        max_bytes_billed=int(os.getenv("MAX_BYTES_BILLED", "1000000000")),
        source_project=os.getenv("SOURCE_PROJECT", "basedosdados"),
        source_dataset=os.getenv("SOURCE_DATASET", "br_inep_avaliacao_alfabetizacao"),
        dataset_silver=os.getenv("BQ_DATASET_SILVER", "silver"),
        dataset_gold=os.getenv("BQ_DATASET_GOLD", "gold"),
        dataset_monitoring=os.getenv("BQ_DATASET_MONITORING", "monitoramento"),
        runs_table=os.getenv("RUNS_TABLE", "execucoes"),
        pubsub_topic=os.getenv("PUBSUB_TOPIC", "eventos-uf"),
        pubsub_subscription=os.getenv("PUBSUB_SUBSCRIPTION", "eventos-uf-consumidor"),
        quality_table=os.getenv("QUALITY_TABLE", "qualidade"),
        dataset_staging=os.getenv("DATASET_STAGING", "staging"),
        directory_dataset=os.getenv("DIRECTORY_DATASET", "br_bd_diretorios_brasil"),
        directory_table=os.getenv("DIRECTORY_TABLE", "municipio"),
        alert_topic=os.getenv("ALERT_PUBSUB_TOPIC", "alertas-pipeline"),
    )
