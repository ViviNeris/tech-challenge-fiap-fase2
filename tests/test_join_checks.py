from collections import Counter
from types import SimpleNamespace

from tc_alfabetizacao.quality.engine import Rule
from tc_alfabetizacao.quality.join_checks import REDE_MAP, build_rules


def settings():
    return SimpleNamespace(
        project_id="projeto", dataset_staging="staging",
        staging_table_id=lambda table: f"projeto.staging.{table}",
    )


def grouped_rules():
    rules = build_rules(settings())
    types = [rule for rule in rules if "__tipo_" in rule.name]
    values = [rule for rule in rules if "__valores_" in rule.name]
    directory = [rule for rule in rules if rule.table == "diretorio_municipio"]
    mapping = [
        rule for rule in rules
        if rule not in types and rule not in values and rule not in directory
    ]
    return rules, types, values, mapping, directory


def test_rule_counts_and_unique_names():
    rules, types, values, mapping, directory = grouped_rules()
    assert len(rules) == 44
    assert len({rule.name for rule in rules}) == 44
    assert all(isinstance(rule, Rule) for rule in rules)
    assert (len(types), len(values), len(mapping), len(directory)) == (18, 14, 9, 3)
    assert Counter(rule.table for rule in types) == {
        "alunos": 10,
        "meta_alfabetizacao_uf": 3,
        "meta_alfabetizacao_municipio": 3,
        "meta_alfabetizacao_brasil": 2,
    }


def test_type_rules_fail_when_metadata_missing():
    _, types, _, _, _ = grouped_rules()
    assert all(rule.severity == "bloqueante" for rule in types)
    assert all("INFORMATION_SCHEMA.COLUMNS" in rule.sql for rule in types)
    assert all("COUNT(*) = 1" in rule.sql for rule in types)
    assert all("CROSS JOIN" in rule.sql for rule in types)
    assert all("`projeto.staging.INFORMATION_SCHEMA.COLUMNS`" in rule.sql for rule in types)


def test_value_rules_use_left_join_and_are_informative():
    _, _, values, _, _ = grouped_rules()
    assert all(rule.severity == "informativa" and rule.limit == 0 for rule in values)
    assert all("LEFT JOIN" in rule.sql and "IS NULL" in rule.sql for rule in values)
    assert all("NOT IN" not in rule.sql for rule in values)
    assert all(rule.sql.count("SELECT DISTINCT") == 2 for rule in values)
    assert all("SELECT COUNT(*) AS valor" in rule.sql for rule in values)
    for rule in values:
        assert f"`projeto.staging.{rule.table}`" in rule.sql
    dictionary = [rule for rule in values if rule.name.endswith("_em_dicionario")]
    assert len(dictionary) == 5
    assert all("`id_tabela` = 'alunos'" in rule.sql for rule in dictionary)
    assert all("`nome_coluna` = '" in rule.sql for rule in dictionary)
    assert all(
        "SELECT DISTINCT `chave` FROM `projeto.staging.dicionario` "
        "WHERE `id_tabela` = 'alunos' AND `nome_coluna` = '" in rule.sql
        for rule in dictionary
    )
    for table in ("meta_alfabetizacao_uf", "meta_alfabetizacao_municipio"):
        year_rule = next(rule for rule in values if rule.name.startswith(f"{table}__valores_ano_"))
        assert "07/12/2026" in year_rule.description
        assert "2023 a 2025" in year_rule.description
    rede_rule = next(
        rule for rule in values
        if rule.name == "alunos__valores_rede_sem_correspondencia_em_municipio"
    )
    assert "rede '4' (Privada, 25 linhas em 2024)" in rede_rule.description
    assert "0, 2, 3 e 5" in rede_rule.description


def test_mapping_rules_and_proofs():
    _, _, _, mapping, _ = grouped_rules()
    assert REDE_MAP == {"Pública": "5", "Municipal": "3", "Estadual": "2"}
    rules = {rule.name: rule for rule in mapping}
    assert "STARTS_WITH" in rules["uf__rede_mapa_no_dicionario"].sql
    for name, rule in rules.items():
        if name.endswith("__prova_rede_linhas_comparadas"):
            assert rule.severity == "informativa"
            assert rule.operator == ">="
            assert rule.limit in (27, 1)
        elif name.endswith("__prova_rede_fora_da_tolerancia"):
            assert rule.severity == "informativa"
            assert rule.operator == "<="
            assert rule.limit == 0
        else:
            assert rule.severity == "bloqueante"
    for table, target, tolerance, limit, description, known_difference in (
        ("meta_alfabetizacao_uf", "uf", 0.5, 0.95, "rede 5 de uf", "SC"),
        ("meta_alfabetizacao_municipio", "municipio", 0.1, 0.99,
         "rede 3 de municipio", "3 municípios em 2023"),
    ):
        proportion = rules[f"{table}__prova_rede_proporcao_na_tolerancia"]
        outside = rules[f"{table}__prova_rede_fora_da_tolerancia"]
        compared = rules[f"{table}__prova_rede_linhas_comparadas"]
        assert proportion.severity == "bloqueante"
        assert proportion.operator == ">="
        assert proportion.limit == limit
        assert f"SAFE_DIVIDE(COUNTIF(ABS(" in proportion.sql
        assert f"<= {tolerance}), COUNT(*))" in proportion.sql
        assert "CASE m.`rede`" in proportion.sql
        assert "IS NOT NULL" in proportion.sql
        assert description in proportion.description
        assert outside.severity == "informativa"
        assert outside.operator == "<="
        assert outside.limit == 0
        assert f"> {tolerance})" in outside.sql
        assert known_difference in outside.description
        assert proportion.sql.split(" AS valor ", 1)[1] == outside.sql.split(" AS valor ", 1)[1]
        assert proportion.sql.split(" AS valor ", 1)[1] == compared.sql.split(" AS valor ", 1)[1]
        assert f"{table}__prova_rede_igual_{target}" not in rules


def test_directory_rules_reuse_bronze_checks():
    _, _, _, _, directory = grouped_rules()
    assert {rule.name for rule in directory} == {
        "diretorio_municipio__linhas_minimas",
        "diretorio_municipio__chave_duplicada",
        "diretorio_municipio__chave_nula",
    }
    assert all(rule.severity == "bloqueante" for rule in directory)
    assert all("`projeto.staging.diretorio_municipio`" in rule.sql for rule in directory)
