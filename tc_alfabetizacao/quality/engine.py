"""Executa regras de qualidade e persiste seus resultados no BigQuery."""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from google.api_core.exceptions import GoogleAPICallError
from google.cloud import bigquery

from tc_alfabetizacao.config import Settings

SEVERITIES = ("bloqueante", "informativa")
OPERATORS = ("<=", ">=")


@dataclass(frozen=True)
class Rule:
    name: str
    severity: str
    table: str
    description: str
    sql: str
    operator: str
    limit: float

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("O nome da regra não pode ser vazio.")
        if self.severity not in SEVERITIES:
            raise ValueError(f"Severidade inválida: {self.severity}")
        if self.operator not in OPERATORS:
            raise ValueError(f"Operador inválido: {self.operator}")


def evaluate(value: float | None, operator: str, limit: float) -> bool:
    """Compara o valor medido ao limite, sem efeitos colaterais."""
    if value is None:
        return False
    if operator == "<=":
        return value <= limit
    if operator == ">=":
        return value >= limit
    raise ValueError(f"Operador inválido: {operator}")


@dataclass
class RuleResult:
    run_id: str
    regra: str
    severidade: str
    tabela: str
    valor: float | None
    operador: str
    limite: float
    status: str
    executado_em: datetime
    descricao: str
    erro: str | None = None


SCHEMA = [
    bigquery.SchemaField("run_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("regra", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("severidade", "STRING"),
    bigquery.SchemaField("tabela", "STRING"),
    bigquery.SchemaField("valor", "FLOAT", mode="NULLABLE"),
    bigquery.SchemaField("operador", "STRING"),
    bigquery.SchemaField("limite", "FLOAT"),
    bigquery.SchemaField("status", "STRING"),
    bigquery.SchemaField("executado_em", "TIMESTAMP"),
    bigquery.SchemaField("descricao", "STRING"),
    bigquery.SchemaField("erro", "STRING", mode="NULLABLE"),
]


class QualityGateError(Exception):
    def __init__(self, failed: list[RuleResult]) -> None:
        self.failed = failed
        details = ", ".join(
            f"{item.regra} (valor: {item.valor}"
            f"{f', erro: {item.erro}' if item.erro is not None else ''})"
            for item in failed
        )
        super().__init__(f"Regras bloqueantes reprovadas: {details}")


def run_rule(client, rule: Rule, max_bytes_billed: int) -> float | None:
    job_config = bigquery.QueryJobConfig(maximum_bytes_billed=max_bytes_billed)
    rows = list(client.query(rule.sql, job_config=job_config).result())
    if len(rows) != 1:
        raise ValueError(
            f"A regra {rule.name} deve retornar exatamente uma linha; retornou {len(rows)}."
        )
    if "valor" not in rows[0].keys():
        raise ValueError(f"A regra {rule.name} deve retornar a coluna 'valor'.")
    value = rows[0]["valor"]
    return float(value) if value is not None else None


def persist_results(client, table_id: str, results: list[RuleResult]) -> None:
    if not results:
        return
    rows = [
        {
            key: value.isoformat() if isinstance(value, datetime) else value
            for key, value in asdict(result).items()
        }
        for result in results
    ]
    job_config = bigquery.LoadJobConfig(
        schema=SCHEMA,
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
        create_disposition=bigquery.CreateDisposition.CREATE_IF_NEEDED,
    )
    client.load_table_from_json(rows, table_id, job_config=job_config).result()


def run_quality_gate(
    client, settings: Settings, run_id: str, rules: list[Rule]
) -> list[RuleResult]:
    results = []
    for rule in rules:
        try:
            value = run_rule(client, rule, settings.max_bytes_billed)
            erro = None
        except (ValueError, GoogleAPICallError) as exc:
            value = None
            erro = str(exc)[:500]
        results.append(
            RuleResult(
                run_id=run_id,
                regra=rule.name,
                severidade=rule.severity,
                tabela=rule.table,
                valor=value,
                operador=rule.operator,
                limite=rule.limit,
                status="aprovada" if evaluate(value, rule.operator, rule.limit) else "reprovada",
                executado_em=datetime.now(timezone.utc),
                descricao=rule.description,
                erro=erro,
            )
        )
    persist_results(client, settings.quality_table_id, results)
    failed = [
        result
        for result in results
        if result.severidade == "bloqueante" and result.status == "reprovada"
    ]
    if failed:
        raise QualityGateError(failed)
    return results
