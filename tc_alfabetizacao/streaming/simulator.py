"""Simulador de eventos: valores reais da tabela uf; entrega simulada."""
import random
import uuid
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import pandas as pd
from google.cloud import storage

from tc_alfabetizacao.config import ConfigError, load_settings

EVENT_TYPE = "indicador_uf_atualizado"
ORIGEM = "simulado"
INVALID_KINDS = ("campo_ausente", "tipo_errado", "uf_inexistente", "taxa_fora_faixa")
OUTPUT = Path("evidence") / "stream_events_sample.md"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_event_id(rng: random.Random) -> str:
    return str(uuid.UUID(int=rng.getrandbits(128), version=4))


def build_event(row: dict, rng: random.Random, now=_utc_now) -> dict:
    return {
        "event_id": new_event_id(rng),
        "event_type": EVENT_TYPE,
        "sigla_uf": str(row["sigla_uf"]),
        "ano": int(row["ano"]),
        "rede": str(row["rede"]),
        "serie": str(row["serie"]),
        "taxa_alfabetizacao": float(row["taxa_alfabetizacao"]),
        "produced_at": now().isoformat(),
        "origem": ORIGEM,
    }


def make_invalid(event: dict, kind: str, rng: random.Random) -> dict:
    bad = dict(event)
    bad["event_id"] = new_event_id(rng)
    if kind == "campo_ausente":
        bad["sigla_uf"] = None
    elif kind == "tipo_errado":
        bad["ano"] = "dois mil e vinte e cinco"
    elif kind == "uf_inexistente":
        bad["sigla_uf"] = "ZZ"
    elif kind == "taxa_fora_faixa":
        bad["taxa_alfabetizacao"] = 135.0
    else:
        raise ValueError(f"Tipo de defeito desconhecido: {kind}")
    return bad


def generate_events(df: pd.DataFrame, seed: int = 42, n_valid: int = 20,
                    n_duplicates: int = 3, n_invalid_per_kind: int = 2,
                    now=_utc_now) -> list:
    """Devolve lista de (evento, rótulo). O rótulo não faz parte do evento."""
    total = n_valid + len(INVALID_KINDS) * n_invalid_per_kind
    if len(df) < total:
        raise ValueError(f"Linhas insuficientes: preciso de {total}, tenho {len(df)}")
    rng = random.Random(seed)
    rows = df.sample(n=total, random_state=seed).to_dict("records")
    valid = [(build_event(r, rng, now), "valido") for r in rows[:n_valid]]

    invalid, i = [], n_valid
    for kind in INVALID_KINDS:
        for _ in range(n_invalid_per_kind):
            base = build_event(rows[i], rng, now)
            invalid.append((make_invalid(base, kind, rng), f"invalido:{kind}"))
            i += 1

    stream = valid + invalid
    rng.shuffle(stream)
    for original, _ in rng.sample(valid, n_duplicates):
        idx = next(k for k, (e, _) in enumerate(stream) if e["event_id"] == original["event_id"])
        stream.insert(rng.randint(idx + 1, len(stream)), (dict(original), "duplicado"))
    return stream


def latest_uf_run(gcs, bucket: str) -> str:
    runs = {
        b.name.split("/")[2].removeprefix("run_id=")
        for b in gcs.list_blobs(bucket, prefix="bronze/uf/")
    }
    if not runs:
        raise RuntimeError("Nenhuma carga da tabela uf encontrada na Bronze.")
    return max(runs)


def load_uf_rows(gcs, bucket: str, run_id: str) -> pd.DataFrame:
    frames = [
        pd.read_parquet(BytesIO(b.download_as_bytes()))
        for b in gcs.list_blobs(bucket, prefix=f"bronze/uf/run_id={run_id}/")
    ]
    df = pd.concat(frames, ignore_index=True)
    return df.dropna(subset=["taxa_alfabetizacao"])


def format_report(stream: list, run_id: str) -> str:
    counts = {}
    for _, label in stream:
        counts[label] = counts.get(label, 0) + 1
    lines = [
        "# Evidência: eventos simulados (amostra)",
        "",
        f"Valores reais da tabela `uf`, Bronze `run_id={run_id}`. Entrega simulada (`origem = {ORIGEM}`).",
        "O rótulo existe só neste relatório; o evento publicado não o contém.",
        "",
        "| # | rótulo | event_id | sigla_uf | ano | rede | taxa | produced_at |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for n, (e, label) in enumerate(stream, start=1):
        lines.append(
            f"| {n} | {label} | {e['event_id'][:8]} | {e['sigla_uf']} | {e['ano']} | "
            f"{e['rede']} | {e['taxa_alfabetizacao']} | {e['produced_at']} |"
        )
    lines += ["", f"Total: {len(stream)} eventos"]
    lines += [f"- {label}: {n}" for label, n in sorted(counts.items())]
    return "\n".join(lines) + "\n"


def main() -> None:
    s = load_settings()
    if not s.bucket:
        raise ConfigError("GCS_BUCKET ausente. Veja o arquivo .env.example")
    gcs = storage.Client(project=s.project_id)
    run_id = latest_uf_run(gcs, s.bucket)
    stream = generate_events(load_uf_rows(gcs, s.bucket, run_id))
    report = format_report(stream, run_id)
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()