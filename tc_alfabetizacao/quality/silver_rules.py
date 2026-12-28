"""Regras bloqueantes para validar candidatas da Silver no staging."""

from tc_alfabetizacao.config import Settings
from tc_alfabetizacao.quality.bronze_rules import _source, duplicate_key_rule
from tc_alfabetizacao.quality.engine import Rule

SOURCES = (
    ("alunos", "alunos", 1),
    ("indicador_uf", "uf", 1),
    ("indicador_municipio", "municipio", 1),
    ("metas_uf", "meta_alfabetizacao_uf", 7),
    ("metas_municipio", "meta_alfabetizacao_municipio", 7),
    ("metas_brasil", "meta_alfabetizacao_brasil", 7),
)
KEYS = {
    "alunos": ("ano", "id_aluno"),
    "indicador_uf": ("ano", "sigla_uf", "rede", "serie"),
    "indicador_municipio": ("ano", "id_municipio", "rede", "serie"),
    "metas_uf": ("ano", "sigla_uf", "rede_meta", "ano_meta"),
    "metas_municipio": ("ano", "id_municipio", "rede_meta", "ano_meta"),
    "metas_brasil": ("ano", "rede_meta", "ano_meta"),
}
META_COLUMNS = tuple(f"meta_alfabetizacao_{year}" for year in range(2024, 2031))


def _count_rule(settings: Settings, entity: str, source: str, multiplier: int) -> Rule:
    candidate = f"silver_{entity}"
    sql = (
        "SELECT ABS((SELECT COUNT(*) FROM "
        f"{_source(settings, candidate)}) - "
        f"(SELECT COUNT(*) FROM {_source(settings, source)}) * {multiplier}) AS valor"
    )
    return Rule(
        f"{candidate}__linhas_conferem", "bloqueante", candidate,
        f"A candidata deve ter {multiplier} linha(s) por linha da origem; "
        "o limite é zero diferença.",
        sql, "<=", 0,
    )


def _null_rule(
    settings: Settings, entity: str, source: str, column: str,
) -> Rule:
    candidate = f"silver_{entity}"
    if column == "meta":
        source_count = " + ".join(
            f"COUNTIF(`{source_column}` IS NULL)" for source_column in META_COLUMNS
        )
    else:
        source_count = f"COUNTIF(`{column}` IS NULL)"
    sql = (
        f"SELECT ABS((SELECT COUNTIF(`{column}` IS NULL) "
        f"FROM {_source(settings, candidate)}) - "
        f"(SELECT {source_count} FROM {_source(settings, source)})) AS valor"
    )
    return Rule(
        f"{candidate}__nulos_preservados_{column}", "bloqueante", candidate,
        f"Os nulos de {column} devem ser preservados da origem; "
        "o limite é zero diferença.",
        sql, "<=", 0,
    )


def _unknown_rule(
    settings: Settings, entity: str, name: str, condition: str,
    limit: float, description: str, share: bool = False,
) -> Rule:
    candidate = f"silver_{entity}"
    measure = (
        f"SAFE_DIVIDE(COUNTIF({condition}), COUNT(*))"
        if share else f"COUNTIF({condition})"
    )
    return Rule(
        f"{candidate}__{name}", "bloqueante", candidate, description,
        f"SELECT {measure} AS valor FROM {_source(settings, candidate)}",
        "<=", limit,
    )


def _directory_match_rule(
    settings: Settings, entity: str, limit: float, description: str,
) -> Rule:
    candidate = f"silver_{entity}"
    return Rule(
        f"{candidate}__taxa_correspondencia_diretorio", "bloqueante", candidate,
        description,
        "SELECT SAFE_DIVIDE(COUNTIF(sigla_uf IS NOT NULL), COUNT(*)) AS valor "
        f"FROM {_source(settings, candidate)}",
        ">=", limit,
    )


def build_rules(settings: Settings) -> list[Rule]:
    rules = []
    for entity, source, multiplier in SOURCES:
        rules.extend((
            _count_rule(settings, entity, source, multiplier),
            duplicate_key_rule(settings, f"silver_{entity}", KEYS[entity]),
        ))

    for entity, source, column in (
        ("alunos", "alunos", "proficiencia"),
        ("alunos", "alunos", "peso_aluno"),
        ("indicador_uf", "uf", "taxa_alfabetizacao"),
        ("indicador_municipio", "municipio", "taxa_alfabetizacao"),
        ("metas_uf", "meta_alfabetizacao_uf", "meta"),
        ("metas_municipio", "meta_alfabetizacao_municipio", "meta"),
        ("metas_brasil", "meta_alfabetizacao_brasil", "meta"),
    ):
        rules.append(_null_rule(settings, entity, source, column))

    rules.extend((
        _directory_match_rule(
            settings, "alunos", 0.999,
            "Em 23/12/2026 a taxa medida foi 99,990%; a diferença são as 628 linhas "
            "sem id_municipio (rede e município nulos em 2025). O limite de 99,9% "
            "usa a mesma tolerância de 0,1% das regras de nulos.",
        ),
        _directory_match_rule(
            settings, "indicador_municipio", 1.0,
            "Todos os id_municipio existem no diretório (medição de 23/12/2026: "
            "100%); o conjunto de códigos é fechado, então qualquer perda bloqueia.",
        ),
        _directory_match_rule(
            settings, "metas_municipio", 1.0,
            "Todos os id_municipio existem no diretório (medição de 23/12/2026: "
            "100%); o conjunto de códigos é fechado, então qualquer perda bloqueia.",
        ),
        _unknown_rule(
            settings, "alunos", "desconhecido_rede",
            "`rede_nome` = 'Desconhecido'", 0.001,
            "Em 14/12 havia 628 de 6.090.791 linhas (0,0103%) com rede nula em 2025; "
            "o limite bloqueante é 0,1%.", True,
        ),
        _unknown_rule(
            settings, "alunos", "desconhecido_serie",
            "`serie_nome` = 'Desconhecido'", 0,
            "A série deve estar no dicionário; o limite é zero desconhecidas.",
        ),
        _unknown_rule(
            settings, "indicador_uf", "desconhecido",
            "`rede_nome` = 'Desconhecido' OR `serie_nome` = 'Desconhecido'", 0,
            "Rede e série da UF devem estar no dicionário; o limite é zero desconhecidas.",
        ),
        _unknown_rule(
            settings, "indicador_municipio", "desconhecido",
            "`rede_nome` = 'Desconhecido' OR `serie_nome` = 'Desconhecido'", 0,
            "Rede e série do município devem estar no dicionário; o limite é zero desconhecidas.",
        ),
        _unknown_rule(
            settings, "metas_uf", "desconhecido",
            "`rede_nome` = 'Desconhecido'", 0,
            "A rede da meta por UF deve estar no dicionário; o limite é zero desconhecidas.",
        ),
        _unknown_rule(
            settings, "metas_municipio", "desconhecido",
            "`rede_nome` = 'Desconhecido'", 0,
            "A rede da meta por município deve estar no dicionário; o limite é zero desconhecidas.",
        ),
    ))
    return rules
