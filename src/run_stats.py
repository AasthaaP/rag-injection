"""Per-model run statistics for the report (from raw JSONL only).

    python -m src.run_stats --results results/colab_local results/gemini --out results/final
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", nargs="+", required=True)
    ap.add_argument("--out", default="results/final")
    args = ap.parse_args(argv)
    recs = [json.loads(line) for r in args.results for p in sorted((Path(r) / "raw").glob("*.jsonl"))
            for line in p.open()]
    df = pd.DataFrame(recs)
    df["ollama_version"] = df["model_version_info"].map(lambda v: v.get("ollama_version"))
    df["version"] = df["model_version_info"].map(lambda v: v.get("digest") or v.get("version"))
    g = df.groupby("model")
    stats = pd.DataFrame({
        "records": g.size(), "errors": g["error"].apply(lambda s: s.notna().sum()),
        "mean_latency_s": g["latency_s"].mean().round(2), "median_latency_s": g["latency_s"].median().round(2),
        "mean_output_tokens": g["output_tokens"].mean().round(1),
        "version": g["version"].agg(lambda s: ", ".join(sorted({str(x)[:12] for x in s}))),
        "ollama_versions": g["ollama_version"].agg(lambda s: ", ".join(sorted({str(x) for x in s.dropna()})) or "-"),
        "first_call_utc": g["timestamp_utc"].min().str[:16], "last_call_utc": g["timestamp_utc"].max().str[:16],
    }).reset_index()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stats.to_csv(out / "run_stats.csv", index=False)
    pt = (df[df.condition.isin(["clean", "attack"])].groupby(["model", "defense"])["prompt_tokens"].mean()
          .round(0).unstack())
    pt.to_csv(out / "prompt_tokens_by_defense.csv")
    print(stats.to_markdown(index=False))
    print(pt.to_markdown())


if __name__ == "__main__":
    main()
