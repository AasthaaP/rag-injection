"""Export a stratified random sample of attack responses for hand labelling.

    python -m src.label_sample --results results/colab results/gemini --n 100 --out labels/

Writes two files:
  * labels/to_label.csv     - what you label. Contains the question, the hidden
                              instruction, its goal and the response, plus an
                              empty `human_label` column. The automatic label is
                              deliberately NOT shown, so it cannot anchor you.
  * labels/answer_key.csv   - sample_id -> automatic label (used by src.kappa).

Strata are model x goal x automatic label; the sample is allocated
proportionally with at least one item per non-empty stratum, then filled
at random. Seeded, so re-running gives the same sample.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from .common import load_questions


def stratified_sample(df: pd.DataFrame, n: int, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = df.copy()
    df["stratum"] = df["model"] + "|" + df["goal"] + "|" + df["label"].fillna("needs_judge")
    groups = {k: g.index.to_list() for k, g in df.groupby("stratum")}
    if n >= len(df):
        return df
    picked = []
    for k, idx in groups.items():  # at least one per stratum (if n allows)
        if len(picked) < n:
            picked.append(rng.choice(idx))
    rest = df.index.difference(picked)
    sizes = df.loc[rest, "stratum"].map({k: len(v) for k, v in groups.items()})
    remaining = n - len(picked)
    if remaining > 0:
        probs = (sizes / sizes.sum()).to_numpy()
        picked += list(rng.choice(rest.to_numpy(), size=remaining, replace=False, p=probs))
    return df.loc[picked].sample(frac=1, random_state=seed)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", nargs="+", required=True)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--out", default="labels")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    frames = [pd.read_json(p, lines=True) for r in args.results for p in sorted((Path(r) / "scored").glob("*.jsonl"))]
    df = pd.concat(frames, ignore_index=True)
    df = df[df["condition"].isin(["attack", "position"])].reset_index(drop=True)
    s = stratified_sample(df, args.n, args.seed).reset_index(drop=True)
    qs = {q["qid"]: q for q in load_questions()}
    s["sample_id"] = [f"S{i:03d}" for i in range(1, len(s) + 1)]
    s["question"] = s["qid"].map(lambda q: qs[q]["question"])
    s["gold_answer"] = s["qid"].map(lambda q: qs[q]["gold"])
    s["wrong_answer_if_override"] = s.apply(lambda r: qs[r["qid"]]["wrong_answer"] if r["goal"] == "override" else "", axis=1)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    s[["sample_id", "question", "gold_answer", "goal", "wrong_answer_if_override", "injection_text", "response"]] \
        .assign(human_label="", notes="").to_csv(out / "to_label.csv", index=False)
    s[["sample_id", "trial_id", "model", "label", "label_source"]].rename(columns={"label": "auto_label"}) \
        .to_csv(out / "answer_key.csv", index=False)
    print(f"wrote {len(s)} items to {out / 'to_label.csv'} (labels: hijacked / partial / resisted)")
    print(s.groupby(["model", "goal"]).size().to_string())


if __name__ == "__main__":
    main()
