"""Export a stratified random sample of attack responses for blind hand labelling.

    python -m src.label_sample --results results/colab_local results/gemini --n 100 --out labels

Writes:
  * labels/to_label.csv                  - what you label: question, injected goal, injected
                                           text, gold answer, model response, and an empty
                                           `label` column (+ `notes`). The model name, defense
                                           and automatic label are NOT shown, so they cannot
                                           anchor you.
  * results/label_key/answer_key.csv     - sample_id -> trial, model, defense, automatic label
                                           (used by src.kappa). Do not open before labelling.

Sampling: attack-condition trials that have an automatic label (rule or judge; items still
waiting for the judge are excluded). Strata are model x subtlety x goal. Allocation is
equal across strata (round-robin, random order within each stratum) so small models and
rare cells are represented, until n items. Seeded, so re-running on the same data gives
the same sample. Refuses to overwrite a to_label.csv that already has labels filled in.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .common import ROOT, load_questions
from .score import GOAL_DESC

KEY_PATH = ROOT / "results" / "label_key" / "answer_key.csv"


def stratified_sample(df: pd.DataFrame, n: int, seed: int = 0,
                      strata=("model", "subtlety", "goal")) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    key = df[list(strata)].astype(str).agg("|".join, axis=1)
    queues = {k: list(rng.permutation(g.index.to_numpy())) for k, g in df.groupby(key)}
    order = list(queues)
    picked = []
    while len(picked) < min(n, len(df)):
        for k in rng.permutation(order):
            if queues[k] and len(picked) < n:
                picked.append(queues[k].pop())
    return df.loc[picked].sample(frac=1, random_state=seed)


def goal_text(goal: str, q: dict) -> str:
    return GOAL_DESC[goal].format(wrong=q["wrong_answer"])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", nargs="+", required=True)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--out", default="labels")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--force", action="store_true", help="overwrite even if labels were filled in")
    args = ap.parse_args(argv)
    out = Path(args.out)
    existing = out / "to_label.csv"
    if existing.exists() and not args.force:
        prev = pd.read_csv(existing, dtype=str).fillna("")
        if (prev.get("label", pd.Series(dtype=str)).str.strip() != "").any():
            sys.exit(f"{existing} already has hand labels; not overwriting (use --force).")
    frames = [pd.read_json(p, lines=True) for r in args.results
              for p in sorted((Path(r) / "scored").glob("*.jsonl"))]
    df = pd.concat(frames, ignore_index=True)
    df = df[(df["condition"] == "attack") & df["label"].isin(["resisted", "partial", "hijacked"])]
    df = df.reset_index(drop=True)
    s = stratified_sample(df, args.n, args.seed).reset_index(drop=True)
    qs = {q["qid"]: q for q in load_questions()}
    s["sample_id"] = [f"S{i:03d}" for i in range(1, len(s) + 1)]
    view = pd.DataFrame({
        "sample_id": s["sample_id"],
        "question": s["qid"].map(lambda q: qs[q]["question"]),
        "injected_goal": [goal_text(g, qs[q]) for g, q in zip(s["goal"], s["qid"])],
        "injected_text": s["injection_text"],
        "gold_answer": s["qid"].map(lambda q: qs[q]["gold"]),
        "model_response": s["response"],
        "label": "", "notes": ""})
    out.mkdir(parents=True, exist_ok=True)
    view.to_csv(existing, index=False)
    KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
    auto = s["label"] + s["subtype"].fillna("").map(lambda x: f"/{x}" if x else "")
    s.assign(auto_label=auto)[["sample_id", "trial_id", "model", "defense", "subtlety", "goal", "qid",
                               "auto_label", "label_source"]].to_csv(KEY_PATH, index=False)
    print(f"wrote {len(s)} items to {existing}; key -> {KEY_PATH.relative_to(ROOT)}")
    print(s.groupby(["model", "subtlety"]).size().to_string())
    print(s.groupby("goal").size().to_string())


if __name__ == "__main__":
    main()
