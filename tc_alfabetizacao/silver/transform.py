"""Gera SQL puro para as seis candidatas da Silver no staging."""

import re

from tc_alfabetizacao.config import Settings
from tc_alfabetizacao.quality.join_checks import REDE_MAP

RUN_ID_PATTERN = re.compile(r"\d{8}T\d{6}Z", re.ASCII)
META_YEARS = tuple(range(2024, 2031))
INDICATOR_LEVELS = tuple(f"proporcao_aluno_nivel_{level}" for level in range(9))


def validate_run_id(run_id: str) -> str:
    if not isinstance(run_id, str) or RUN_ID_PATTERN.fullmatch(run_id) is None:
        raise ValueError("run_id inválido: esperado YYYYMMDDTHHMMSSZ.")
    return run_id


def _source(settings: Settings, table: str) -> str:
    return f"`{settings.staging_table_id(table)}`"


def _candidate(settings: Settings, entity: str) -> str:
    return f"`{settings.candidate_table_id(entity)}`"


def _dictionary_join(settings: Settings, table: str, column: str, alias: str, key: str) -> str:
    return (
        f"LEFT JOIN {_source(settings, 'dicionario')} {alias} "
        f"ON {alias}.`id_tabela` = '{table}' "
        f"AND {alias}.`nome_coluna` = '{column}' "
        f"AND {alias}.`chave` = {key}"
    )


def _network_case(alias: str) -> str:
    branches = " ".join(
        f"WHEN '{label}' THEN '{code}'" for label, code in REDE_MAP.items()
    )
    return f"CASE {alias}.`rede` {branches} END"


def _meta_unpivot() -> str:
    columns = ", ".join(
        f"meta_alfabetizacao_{year} AS '{year}'" for year in META_YEARS
    )
    return f"UNPIVOT INCLUDE NULLS (meta FOR ano_meta IN ({columns}))"


def build_alunos_sql(settings: Settings, run_id: str) -> str:
    validate_run_id(run_id)
    return (
        f"CREATE OR REPLACE TABLE {_candidate(settings, 'alunos')} "
        "PARTITION BY RANGE_BUCKET(ano, GENERATE_ARRAY(2020, 2040, 1)) "
        "CLUSTER BY sigla_uf, rede AS\n"
        "SELECT\n"
        "  a.`ano`, a.`id_aluno`, a.`id_escola`, a.`id_municipio`,\n"
        "  dir.`sigla_uf`, a.`rede`,\n"
        "  COALESCE(d_rede.`valor`, 'Desconhecido') AS rede_nome,\n"
        "  a.`serie`, COALESCE(d_serie.`valor`, 'Desconhecido') AS serie_nome,\n"
        "  a.`caderno`,\n"
        "  CASE a.`presenca` WHEN '1' THEN TRUE WHEN '0' THEN FALSE END AS presente,\n"
        "  CASE a.`preenchimento_caderno` WHEN '1' THEN TRUE WHEN '0' THEN FALSE END "
        "AS prova_preenchida,\n"
        "  CASE a.`alfabetizado` WHEN '1' THEN TRUE WHEN '0' THEN FALSE END "
        "AS alfabetizado,\n"
        "  (a.`proficiencia` IS NOT NULL AND a.`peso_aluno` IS NOT NULL) AS avaliado,\n"
        "  a.`proficiencia`, a.`peso_aluno`,\n"
        f"  '{run_id}' AS bronze_run_id, CURRENT_TIMESTAMP() AS processado_em\n"
        f"FROM {_source(settings, 'alunos')} a\n"
        f"LEFT JOIN {_source(settings, 'diretorio_municipio')} dir "
        "ON a.`id_municipio` = dir.`id_municipio`\n"
        f"{_dictionary_join(settings, 'alunos', 'rede', 'd_rede', 'a.`rede`')}\n"
        f"{_dictionary_join(settings, 'alunos', 'serie', 'd_serie', 'a.`serie`')}"
    )


def build_indicator_sql(settings: Settings, entity: str, run_id: str) -> str:
    validate_run_id(run_id)
    sources = {"indicador_uf": ("uf", "sigla_uf"),
               "indicador_municipio": ("municipio", "id_municipio")}
    if entity not in sources:
        raise ValueError(f"Indicador desconhecido: {entity}")
    source, key = sources[entity]
    fields = ["ano", key, "serie", "rede", "taxa_alfabetizacao", "media_portugues"]
    fields.extend(INDICATOR_LEVELS)
    select_fields = [f"i.`{field}`" for field in fields]
    joins = []
    if entity == "indicador_municipio":
        select_fields.insert(2, "dir.`sigla_uf`")
        joins.append(
            f"LEFT JOIN {_source(settings, 'diretorio_municipio')} dir "
            "ON i.`id_municipio` = dir.`id_municipio`"
        )
    select_fields.extend((
        "COALESCE(d_rede.`valor`, 'Desconhecido') AS rede_nome",
        "COALESCE(d_serie.`valor`, 'Desconhecido') AS serie_nome",
        f"'{run_id}' AS bronze_run_id",
        "CURRENT_TIMESTAMP() AS processado_em",
    ))
    joins.extend((
        _dictionary_join(settings, source, "rede", "d_rede", "i.`rede`"),
        _dictionary_join(settings, source, "serie", "d_serie", "i.`serie`"),
    ))
    return (
        f"CREATE OR REPLACE TABLE {_candidate(settings, entity)} AS\n"
        "SELECT\n  " + ",\n  ".join(select_fields) + "\n"
        f"FROM {_source(settings, source)} i\n" + "\n".join(joins)
    )


def build_metas_sql(settings: Settings, entity: str, run_id: str) -> str:
    validate_run_id(run_id)
    sources = {
        "metas_uf": ("meta_alfabetizacao_uf", "sigla_uf", "uf"),
        "metas_municipio": ("meta_alfabetizacao_municipio", "id_municipio", "municipio"),
        "metas_brasil": ("meta_alfabetizacao_brasil", None, None),
    }
    if entity not in sources:
        raise ValueError(f"Metas desconhecidas: {entity}")
    source, key, dictionary_table = sources[entity]
    fields = ["m.`ano`"]
    if key:
        fields.append(f"m.`{key}`")
    joins = []
    if entity == "metas_municipio":
        fields.append("dir.`sigla_uf`")
        joins.append(
            f"LEFT JOIN {_source(settings, 'diretorio_municipio')} dir "
            "ON m.`id_municipio` = dir.`id_municipio`"
        )
    fields.append("m.`rede` AS rede_meta")
    if dictionary_table:
        network = _network_case("m")
        fields.extend((
            f"{network} AS rede",
            "COALESCE(d_rede.`valor`, 'Desconhecido') AS rede_nome",
        ))
        joins.append(_dictionary_join(
            settings, dictionary_table, "rede", "d_rede", network,
        ))
    fields.extend(("m.`taxa_alfabetizacao`", "m.`percentual_participacao`"))
    if entity == "metas_municipio":
        fields.append("m.`nivel_alfabetizacao`")
    fields.extend((
        "CAST(m.`ano_meta` AS INT64) AS ano_meta",
        "m.`meta`",
        "IF(m.`meta` IS NULL, 'sem_meta', 'com_meta') AS situacao_meta",
        f"'{run_id}' AS bronze_run_id",
        "CURRENT_TIMESTAMP() AS processado_em",
    ))
    return (
        f"CREATE OR REPLACE TABLE {_candidate(settings, entity)} AS\n"
        f"WITH metas AS (SELECT * FROM {_source(settings, source)} {_meta_unpivot()})\n"
        "SELECT\n  " + ",\n  ".join(fields) + "\n"
        "FROM metas m" + ("\n" + "\n".join(joins) if joins else "")
    )


def build_sql(settings: Settings, entity: str, run_id: str) -> str:
    if entity == "alunos":
        return build_alunos_sql(settings, run_id)
    if entity in ("indicador_uf", "indicador_municipio"):
        return build_indicator_sql(settings, entity, run_id)
    if entity in ("metas_uf", "metas_municipio", "metas_brasil"):
        return build_metas_sql(settings, entity, run_id)
    raise ValueError(f"Entidade Silver desconhecida: {entity}")
