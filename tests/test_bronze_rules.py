from collections import Counter
from types import SimpleNamespace

from tc_alfabetizacao.quality.bronze_rules import build_rules
from tc_alfabetizacao.quality.engine import Rule


def settings():
    return SimpleNamespace(staging_table_id=lambda table: f"projeto.staging.{table}")


def test_rule_names_are_unique_and_rules_are_valid():
    rules = build_rules(settings())
    assert all(isinstance(rule, Rule) for rule in rules)
    assert len({rule.name for rule in rules}) == len(rules)
    assert len(rules) == 29


def test_rule_counts_by_table():
    counts = Counter(rule.table for rule in build_rules(settings()))
    assert counts == {
        "alunos": 9,
        "municipio": 3,
        "uf": 3,
        "meta_alfabetizacao_brasil": 3,
        "meta_alfabetizacao_uf": 4,
        "meta_alfabetizacao_municipio": 4,
        "dicionario": 3,
    }


def test_alunos_null_share_limits_and_severity():
    rules = {rule.name: rule for rule in build_rules(settings())}
    for column in ("rede", "id_municipio"):
        rule = rules[f"alunos__nulos_{column}"]
        assert rule.limit == 0.001
        assert rule.severity == "bloqueante"
        assert f"`{column}` IS NULL" in rule.sql
    proficiencia = rules["alunos__nulos_proficiencia"]
    assert proficiencia.limit == 0.15
    assert proficiencia.severity == "informativa"
    assert "`preenchimento_caderno` = '1'" in rules[
        "alunos__proficiencia_nula_com_prova_preenchida"
    ].sql


def test_every_sql_uses_quoted_staging_table():
    for rule in build_rules(settings()):
        assert f"`projeto.staging.{rule.table}`" in rule.sql
