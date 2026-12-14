from tc_alfabetizacao.bronze.history_check import (
    build_report,
    compare_snapshots,
    runs_by_table,
)

NAMES = [
    "bronze/alunos/run_id=r1/part-0.parquet",
    "bronze/alunos/run_id=r2/part-0.parquet",
    "bronze/uf/run_id=r1/part-0.parquet",
    "outro/arquivo.txt",
]


def _report(refused=True, deleted=None, changed=None):
    return build_report(
        old_run="r1", new_run="r2", runs={"alunos": {"r1", "r2"}},
        rows_old={"alunos": 5}, rows_new={"alunos": 5}, n_files=3,
        deleted=deleted or [], changed=changed or [], refused=refused,
    )


def test_runs_by_table_groups_run_ids():
    assert runs_by_table(NAMES) == {"alunos": {"r1", "r2"}, "uf": {"r1"}}


def test_compare_detects_deleted_and_changed():
    before = {"a": (1, 1, "x"), "b": (2, 1, "y"), "c": (3, 1, "z")}
    after = {"a": (1, 1, "x"), "b": (2, 2, "y2")}
    assert compare_snapshots(before, after) == (["c"], ["b"])


def test_report_ok_when_all_checks_pass():
    text, ok = _report()
    assert ok and "FALHOU" not in text


def test_report_fails_when_overwrite_not_refused():
    text, ok = _report(refused=False)
    assert not ok and "FALHOU" in text