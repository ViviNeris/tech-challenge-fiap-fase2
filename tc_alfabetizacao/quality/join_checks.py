"""Regras de tipos, chaves e valores para validar os joins do staging."""

from tc_alfabetizacao.config import Settings
from tc_alfabetizacao.quality.bronze_rules import (
    _source,
    duplicate_key_rule,
    null_count_rule,
    row_count_rule,
)
from tc_alfabetizacao.quality.engine import Rule

REDE_MAP = {"Pública": "5", "Municipal": "3", "Estadual": "2"}

JOINS = (
    ("alunos", "municipio", ("id_municipio", "rede", "serie", "ano")),
    ("alunos", "diretorio_municipio", ("id_municipio",)),
    ("meta_alfabetizacao_uf", "uf", ("ano", "sigla_uf", "rede")),
    ("meta_alfabetizacao_municipio", "municipio", ("ano", "id_municipio", "rede")),
    ("meta_alfabetizacao_brasil", "uf", ("ano", "rede")),
)
DICTIONARY_COLUMNS = (
    "rede", "serie", "presenca", "preenchimento_caderno", "alfabetizado",
)


def _type_query(settings: Settings, table: str, column: str) -> str:
    schema = f"`{settings.project_id}.{settings.dataset_staging}.INFORMATION_SCHEMA.COLUMNS`"
    return (
        f"SELECT data_type FROM {schema} "
        f"WHERE table_name = '{table}' AND column_name = '{column}'"
    )


def _type_rule(
    settings: Settings, left: str, left_column: str, right: str, right_column: str,
) -> Rule:
    sql = (
        "SELECT IF(COUNT(*) = 1 AND COUNTIF(l.data_type = r.data_type) = 1, "
        "0, 1) AS valor FROM "
        f"({_type_query(settings, left, left_column)}) l "
        f"CROSS JOIN ({_type_query(settings, right, right_column)}) r"
    )
    return Rule(
        f"{left}__tipo_{left_column}_vs_{right}", "bloqueante", left,
        f"O tipo de {left}.{left_column} deve ser igual ao de "
        f"{right}.{right_column}; coluna ausente também reprova.",
        sql, "<=", 0,
    )


def _value_rule(
    settings: Settings, left: str, left_column: str, right: str, right_column: str,
    dictionary_filter: bool = False,
) -> Rule:
    right_filter = (
        f" WHERE `id_tabela` = 'alunos' AND `nome_coluna` = '{left_column}'"
        if dictionary_filter else ""
    )
    sql = (
        "SELECT COUNT(*) AS valor "
        f"FROM (SELECT DISTINCT `{left_column}` FROM {_source(settings, left)} "
        f"WHERE `{left_column}` IS NOT NULL) l "
        f"LEFT JOIN (SELECT DISTINCT `{right_column}` FROM {_source(settings, right)}"
        f"{right_filter}) r "
        f"ON l.`{left_column}` = r.`{right_column}` "
        f"WHERE r.`{right_column}` IS NULL"
    )
    description = (
        f"Valores distintos não nulos de {left}.{left_column} devem existir em "
        f"{right}.{right_column}; o limite informativo é zero."
    )
    if left in ("meta_alfabetizacao_uf", "meta_alfabetizacao_municipio") and left_column == "ano":
        description += (
            " Uma reprovação informativa pode ser esperada: a tabela uf só tem 2025 "
            "desde a atualização da fonte em 07/12/2026, enquanto as metas têm 2023 a 2025."
        )
    if left == "alunos" and right == "municipio" and left_column == "rede":
        description += (
            " Esperado: alunos tem rede '4' (Privada, 25 linhas em 2024) e municipio "
            "só tem 0, 2, 3 e 5 (0 e 5 são totais derivados)."
        )
    return Rule(
        f"{left}__valores_{left_column}_sem_correspondencia_em_{right}",
        "informativa", left, description, sql, "<=", 0,
    )


def _map_rows_sql() -> str:
    return " UNION ALL ".join(
        f"SELECT '{label}' AS rotulo, '{code}' AS chave"
        for label, code in REDE_MAP.items()
    )


def _case_map(alias: str) -> str:
    branches = " ".join(
        f"WHEN '{label}' THEN '{code}'" for label, code in REDE_MAP.items()
    )
    return f"CASE {alias}.`rede` {branches} END"


def _mapping_rules(settings: Settings) -> list[Rule]:
    dictionary = _source(settings, "dicionario")
    map_sql = _map_rows_sql()
    rules = [Rule(
        "uf__rede_mapa_no_dicionario", "bloqueante", "uf",
        "Os códigos 5, 3 e 2 devem existir no dicionário de rede da uf com "
        "rótulos iniciados por Pública, Municipal e Estadual; o limite é zero ausências.",
        "SELECT COUNTIF(d.`chave` IS NULL) AS valor "
        f"FROM ({map_sql}) esperado LEFT JOIN ("
        f"SELECT `chave`, `valor` FROM {dictionary} "
        "WHERE `id_tabela` = 'uf' AND `nome_coluna` = 'rede'"
        ") d ON d.`chave` = esperado.chave "
        "AND STARTS_WITH(d.`valor`, esperado.rotulo)",
        "<=", 0,
    )]
    for meta in ("meta_alfabetizacao_uf", "meta_alfabetizacao_municipio"):
        source = _source(settings, meta)
        rules.append(Rule(
            f"{meta}__rede_sem_mapeamento", "bloqueante", meta,
            "Toda rede da meta deve corresponder a Pública, Municipal ou Estadual; "
            "o limite é zero valores sem mapeamento.",
            f"SELECT COUNT(DISTINCT m.`rede`) AS valor FROM {source} m "
            f"LEFT JOIN ({map_sql}) mapa ON m.`rede` = mapa.rotulo "
            "WHERE m.`rede` IS NOT NULL AND mapa.rotulo IS NULL",
            "<=", 0,
        ))

    for meta, target, keys, minimum in (
        ("meta_alfabetizacao_uf", "uf", ("ano", "sigla_uf"), 27),
        ("meta_alfabetizacao_municipio", "municipio", ("ano", "id_municipio"), 1),
    ):
        if target == "uf":
            tolerance, minimum_share = 0.5, 0.95
            description = (
                "Hipótese: Pública das metas = rede 5 de uf. Em 2025 a taxa da meta por UF "
                "é inteira (erro de arredondamento até 0,5). Na medição de 23/12/2026, 26 de 27 "
                "UFs ficaram dentro da tolerância; SC diverge 4,18 pontos (pendência a "
                "investigar na Gold). O limite de 95% admite no máximo 1 UF divergente."
            )
            known_difference = "SC"
        else:
            tolerance, minimum_share = 0.1, 0.99
            description = (
                "Hipótese: Municipal das metas = rede 3 de municipio. Na medição de 23/12/2026, "
                "99,94% (2023) e 100% (2024) ficaram dentro de 0,1; o limite de 99% "
                "tolera casos isolados (3 municípios em 2023)."
            )
            known_difference = "3 municípios em 2023"
        on = " AND ".join(f"m.`{key}` = u.`{key}`" for key in keys)
        join_sql = (
            f"FROM {_source(settings, meta)} m "
            f"JOIN {_source(settings, target)} u "
            f"ON {on} AND u.`rede` = {_case_map('m')} "
            "WHERE m.`taxa_alfabetizacao` IS NOT NULL "
            "AND u.`taxa_alfabetizacao` IS NOT NULL"
        )
        difference = "ABS(m.`taxa_alfabetizacao` - u.`taxa_alfabetizacao`)"
        rules.extend((
            Rule(
                f"{meta}__prova_rede_proporcao_na_tolerancia", "bloqueante", meta,
                description,
                f"SELECT SAFE_DIVIDE(COUNTIF({difference} <= {tolerance}), "
                f"COUNT(*)) AS valor {join_sql}",
                ">=", minimum_share,
            ),
            Rule(
                f"{meta}__prova_rede_fora_da_tolerancia", "informativa", meta,
                f"Conta taxas com diferença acima de {tolerance} em {meta} e {target}. "
                "Reprovação informativa é esperada enquanto houver divergências "
                f"conhecidas ({known_difference}).",
                f"SELECT COUNTIF({difference} > {tolerance}) AS valor {join_sql}",
                "<=", 0,
            ),
            Rule(
                f"{meta}__prova_rede_linhas_comparadas", "informativa", meta,
                f"Pelo menos {minimum} linhas com taxas não nulas devem casar pelo "
                "mapeamento de rede para sustentar a comparação.",
                f"SELECT COUNT(*) AS valor {join_sql}",
                ">=", minimum,
            ),
        ))
    return rules


def build_rules(settings: Settings) -> list[Rule]:
    rules = []
    for left, right, columns in JOINS:
        rules.extend(_type_rule(settings, left, column, right, column) for column in columns)
    rules.extend(
        _type_rule(settings, "alunos", column, "dicionario", "chave")
        for column in DICTIONARY_COLUMNS
    )

    for left, right, columns in JOINS:
        comparable = columns
        if left.startswith("meta_alfabetizacao_"):
            comparable = tuple(column for column in columns if column != "rede")
        if left == "meta_alfabetizacao_brasil":
            comparable = ()
        rules.extend(
            _value_rule(settings, left, column, right, column)
            for column in comparable
        )
    rules.extend(
        _value_rule(settings, "alunos", column, "dicionario", "chave", True)
        for column in DICTIONARY_COLUMNS
    )

    rules.extend(_mapping_rules(settings))
    directory = "diretorio_municipio"
    rules.extend((
        row_count_rule(settings, directory),
        duplicate_key_rule(settings, directory, ("id_municipio",)),
        null_count_rule(settings, directory, "chave_nula", ("id_municipio", "sigla_uf")),
    ))
    return rules
