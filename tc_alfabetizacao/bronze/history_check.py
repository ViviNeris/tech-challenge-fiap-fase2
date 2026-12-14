"""Prova da política da Bronze: 2ª carga preserva a 1ª e sobrescrita é recusada."""
from pathlib import Path

from google.cloud import bigquery, storage

from tc_alfabetizacao.bronze.extract import STAGE, extract_table, run_extraction
from tc_alfabetizacao.config import ConfigError, load_settings
from tc_alfabetizacao.monitoring.run_log import new_run_id, track

CHECK_STAGE = "history_check"


def parse_run(name: str):
    parts = name.split("/")
    if len(parts) >= 3 and parts[0] == "bronze" and parts[2].startswith("run_id="):
        return parts[1], parts[2].removeprefix("run_id=")
    return None


def runs_by_table(names) -> dict:
    result = {}
    for name in names:
        parsed = parse_run(name)
        if parsed:
            result.setdefault(parsed[0], set()).add(parsed[1])
    return result


def snapshot(gcs, bucket: str) -> dict:
    return {
        b.name: (b.size, b.generation, b.crc32c)
        for b in gcs.list_blobs(bucket, prefix="bronze/")
    }


def compare_snapshots(before: dict, after: dict):
    deleted = sorted(n for n in before if n not in after)
    changed = sorted(n for n in before if n in after and after[n] != before[n])
    return deleted, changed


def build_report(*, old_run, new_run, runs, rows_old, rows_new, n_files,
                 deleted, changed, refused):
    both = all({old_run, new_run} <= ids for ids in runs.values()) and bool(runs)
    intact = not deleted and not changed
    ok = both and intact and refused

    def mark(flag):
        return "OK" if flag else "FALHOU"

    lines = [
        f"# Evidência: política da Bronze (`{old_run}` x `{new_run}`)",
        "",
        "| tabela | linhas 1ª carga | linhas 2ª carga | iguais |",
        "|---|---|---|---|",
    ]
    for table in sorted(runs):
        a, b = rows_old.get(table), rows_new.get(table)
        lines.append(f"| {table} | {a} | {b} | {'sim' if a == b else 'NÃO'} |")
    lines += [
        "",
        f"- Toda tabela tem as duas cargas lado a lado: **{mark(both)}**",
        f"- 1ª carga intacta ({n_files} arquivos comparados, "
        f"{len(deleted)} removidos, {len(changed)} alterados): **{mark(intact)}**",
        f"- Tentativa de sobrescrever `{old_run}` foi recusada: **{mark(refused)}**",
    ]
    return "\n".join(lines) + "\n", ok


def main() -> None:
    s = load_settings()
    if not s.bucket:
        raise ConfigError("GCS_BUCKET ausente. Veja o arquivo .env.example")
    bq = bigquery.Client(project=s.project_id, location=s.location)
    gcs = storage.Client(project=s.project_id)

    before = snapshot(gcs, s.bucket)
    existing = {r for ids in runs_by_table(before).values() for r in ids}
    if not existing:
        raise RuntimeError("Nenhuma carga anterior encontrada na Bronze.")
    old_run = max(existing)

    new_run = new_run_id()
    print(f"2ª carga: {new_run}")
    run_extraction(bq, gcs, s, new_run)

    refused = False
    try:
        with track(bq, s.runs_table_id, old_run, CHECK_STAGE, "alunos") as rec:
            extract_table(bq, gcs, s, "alunos", old_run, rec)
    except FileExistsError:
        refused = True  # esperado: a trava de imutabilidade recusou

    after = snapshot(gcs, s.bucket)
    deleted, changed = compare_snapshots(
        {n: m for n, m in before.items() if parse_run(n) and parse_run(n)[1] == old_run},
        after,
    )
    n_files = sum(1 for n in before if parse_run(n) and parse_run(n)[1] == old_run)

    log = [dict(r) for r in bq.list_rows(s.runs_table_id)]

    def rows_for(run_id):
        return {
            r["tabela"]: r["linhas_gravadas"]
            for r in log
            if r["etapa"] == STAGE and r["run_id"] == run_id and r["status"] == "sucesso"
        }

    report, ok = build_report(
        old_run=old_run, new_run=new_run, runs=runs_by_table(after.keys()),
        rows_old=rows_for(old_run), rows_new=rows_for(new_run), n_files=n_files,
        deleted=deleted, changed=changed, refused=refused,
    )
    out = Path("evidence") / f"bronze_history_{new_run}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(report)
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()