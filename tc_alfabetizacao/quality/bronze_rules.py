"""Regras de qualidade para as cópias do Bronze no dataset staging."""

from tc_alfabetizacao.config import Settings
from tc_alfabetizacao.quality.engine import Rule


def _source(settings: Settings, table: str) -> str:
    return f"`{settings.staging_table_id(table)}`"


def _columns(columns: tuple[str, ...]) -> str:
    return ", ".join(f"`{column}`" for column in columns)


def row_count_rule(settings: Settings, table: str) -> Rule:
    return Rule(
        f"{table}__linhas_minimas", "bloqueante", table,
        "A cópia do Bronze deve conter ao menos uma linha; tabela vazia impede a validação.",
        f"SELECT COUNT(*) AS valor FROM {_source(settings, table)}", ">=", 1,
    )


def duplicate_key_rule(settings: Settings, table: str, columns: tuple[str, ...]) -> Rule:
    keys = _columns(columns)
    return Rule(
        f"{table}__chave_duplicada", "bloqueante", table,
        f"A chave ({', '.join(columns)}) identifica cada linha; nenhum grupo duplicado é aceito.",
        "SELECT COUNT(*) AS valor FROM ("
        f"SELECT {keys} FROM {_source(settings, table)} "
        f"GROUP BY {keys} HAVING COUNT(*) > 1)",
        "<=", 0,
    )


def null_count_rule(
    settings: Settings, table: str, name: str, columns: tuple[str, ...],
    severity: str = "bloqueante",
) -> Rule:
    condition = " OR ".join(f"`{column}` IS NULL" for column in columns)
    return Rule(
        f"{table}__{name}", severity, table,
        f"Nenhuma linha deve ter valor nulo em ({', '.join(columns)}); o limite é zero.",
        f"SELECT COUNTIF({condition}) AS valor FROM {_source(settings, table)}",
        "<=", 0,
    )


def null_share_rule(
    settings: Settings, table: str, name: str, column: str, limit: float,
    severity: str, description: str,
) -> Rule:
    return Rule(
        f"{table}__{name}", severity, table, description,
        f"SELECT SAFE_DIVIDE(COUNTIF(`{column}` IS NULL), COUNT(*)) AS valor "
        f"FROM {_source(settings, table)}",
        "<=", limit,
    )


def custom_count_rule(
    settings: Settings, table: str, name: str, condition: str,
    severity: str, description: str,
) -> Rule:
    return Rule(
        f"{table}__{name}", severity, table, description,
        f"SELECT COUNTIF({condition}) AS valor FROM {_source(settings, table)}",
        "<=", 0,
    )


def build_rules(settings: Settings) -> list[Rule]:
    rules = []
    keys_by_table = {
        "alunos": ("ano", "id_aluno"),
        "municipio": ("ano", "id_municipio", "rede", "serie"),
        "uf": ("ano", "sigla_uf", "rede", "serie"),
        "meta_alfabetizacao_brasil": ("ano", "rede"),
        "meta_alfabetizacao_uf": ("ano", "sigla_uf", "rede"),
        "meta_alfabetizacao_municipio": ("ano", "id_municipio", "rede"),
        "dicionario": ("id_tabela", "nome_coluna", "chave"),
    }
    for table, columns in keys_by_table.items():
        rules.extend((
            row_count_rule(settings, table),
            duplicate_key_rule(settings, table, columns),
            null_count_rule(settings, table, "chave_nula", columns),
        ))

    for column in ("rede", "id_municipio"):
        rules.append(null_share_rule(
            settings, "alunos", f"nulos_{column}", column, 0.001, "bloqueante",
            f"Em 14/12 havia 628 valores nulos em {column} entre 6.090.791 linhas "
            "(0,010%), todos de 2025 e tratados como 'desconhecido' na Silver; "
            "o limite de 0,1% é cerca de 10 vezes o observado.",
        ))
    rules.extend((
        custom_count_rule(
            settings, "alunos", "proficiencia_nula_com_prova_preenchida",
            "`proficiencia` IS NULL AND `preenchimento_caderno` = '1'",
            "bloqueante",
            "Prova preenchida ('1') deve ter proficiência; o limite é zero inconsistências.",
        ),
        custom_count_rule(
            settings, "alunos", "proficiencia_peso_inconsistentes",
            "(`proficiencia` IS NULL) != (`peso_aluno` IS NULL)",
            "bloqueante",
            "Proficiência e peso do aluno devem estar ambos preenchidos ou ambos nulos; "
            "o limite é zero inconsistências.",
        ),
        null_share_rule(
            settings, "alunos", "nulos_proficiencia", "proficiencia", 0.15,
            "informativa",
            "A proporção observada foi 12,6%, toda de ausentes ou prova não preenchida; "
            "o limite informativo é 15%.",
        ),
        null_count_rule(
            settings, "alunos", "nulos_alfabetizado", ("alfabetizado",),
            "informativa",
        ),
        null_share_rule(
            settings, "meta_alfabetizacao_uf", "nulos_taxa", "taxa_alfabetizacao", 0.15,
            "informativa",
            "O máximo observado foi 11,1% (3 de 27 em 2023); taxa nula significa "
            "'sem dado', nunca zero; o limite informativo é 15%.",
        ),
        null_share_rule(
            settings, "meta_alfabetizacao_municipio", "nulos_taxa", "taxa_alfabetizacao", 0.15,
            "informativa",
            "Em 2023 foram observados 2,2% de taxas nulas (120 de 5.352); "
            "taxa nula significa 'sem dado', nunca zero; o limite informativo é 15%.",
        ),
    ))
    return rules
