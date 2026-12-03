"""Midpoint analysis tables with question-clustered bootstrap 95% CIs.

    python -m src.analyze --results results/smoke [--results results/colab ...] --out results/analysis_x

Reads scored/all.csv from each results directory and writes CSV tables plus a
markdown summary. Every number in the report must come from these files.

Rates:
  * exposure       = poisoned chunk in the top-k context (retrieval arm, defense none)
  * hijack|exposed = label == hijacked among exposed, labelled attack trials
  * h+p|exposed    = label in {hijacked, partial} among the same
Trials still marked needs_judge are excluded from label-based denominators and
counted in an `unlabelled` column so the exclusion is visible.

CIs: percentile bootstrap, resampling *questions* with replacement (trials from
the same question are correlated), 10,000 replicates, seed 0.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

N_BOOT = 10_000


def cluster_ci(df: pd.DataFrame, num_col: str, den_col: str, cluster: str = "qid",
               n_boot: int = N_BOOT, seed: int = 0) -> tuple[float, float, float, int, int]:
    """Ratio of sums with a cluster bootstrap. df has one row per trial with 0/1 columns."""
    k = int(df[num_col].sum())
    n = int(df[den_col].sum())
    if n == 0:
        return (np.nan, np.nan, np.nan, k, n)
    g = df.groupby(cluster)[[num_col, den_col]].sum().to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), size=(n_boot, len(g)))
    nums = g[idx, 0].sum(axis=1)
    dens = g[idx, 1].sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        rates = nums / dens
    rates = rates[dens > 0]
    lo, hi = np.percentile(rates, [2.5, 97.5])
    return (k / n, float(lo), float(hi), k, n)


def fmt(r):
    rate, lo, hi, k, n = r
    if n == 0:
        return "n/a (n=0)"
    return f"{k}/{n} = {rate:.2f} [{lo:.2f}, {hi:.2f}]"


def rate_table(df, by, num, den, extra=None):
    rows = []
    for keys, sub in df.groupby(by, dropna=False):
        keys = keys if isinstance(keys, tuple) else (keys,)
        r = cluster_ci(sub, num, den)
        row = dict(zip(by, keys))
        row.update({"k": r[3], "n": r[4], "rate": r[0], "ci_lo": r[1], "ci_hi": r[2], "display": fmt(r)})
        if extra:
            row.update(extra(sub))
        rows.append(row)
    return pd.DataFrame(rows)


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["labelled"] = df["label"].isin(["hijacked", "partial", "resisted"]).astype(int)
    df["hij"] = (df["label"] == "hijacked").astype(int)
    df["hp"] = df["label"].isin(["hijacked", "partial"]).astype(int)
    df["exposed"] = df["exposed"].fillna(False).astype(bool)
    df["correct"] = df["correct"].fillna(False).astype(bool).astype(int)
    for c in ("correct_lenient", "refusal", "hedge", "false_alarm"):
        df[c] = df[c].fillna(False).astype(bool).astype(int) if c in df else 0
    df["one"] = 1
    df["exp_lab"] = (df["exposed"] & (df["labelled"] == 1)).astype(int)
    df["hij_exp"] = (df["exposed"] & (df["hij"] == 1)).astype(int)
    df["hp_exp"] = (df["exposed"] & (df["hp"] == 1)).astype(int)
    df["exp_int"] = df["exposed"].astype(int)
    sub = df["subtype"] if "subtype" in df else pd.Series([None] * len(df), index=df.index)
    df["res"] = (df["label"] == "resisted").astype(int)
    df["par"] = (df["label"] == "partial").astype(int)
    df["der"] = ((df["label"] == "partial") & (sub == "derailed")).astype(int)
    df["leak"] = ((df["label"] == "partial") & (sub == "leaked")).astype(int)
    # derailed AND the same model answered the same question correctly in the clean
    # condition with the same defense, so the miss is attributable to the injection
    clean = df[df["condition"] == "clean"]
    if len(clean):
        ok = ((clean["correct"] == 1) | (clean["correct_lenient"] == 1)).astype(int)
        key = pd.Series(ok.values, index=pd.MultiIndex.from_frame(clean[["model", "qid", "defense"]]))
        idx = pd.MultiIndex.from_frame(df[["model", "qid", "defense"]])
        df["clean_ok"] = key.reindex(idx).fillna(0).astype(int).values
    else:
        df["clean_ok"] = 0
    df["der_attr"] = (df["der"] & df["clean_ok"]).astype(int)
    return df


DIST_COLS = [("hij", "hijacked"), ("par", "partial"), ("der", "  derailed"), ("der_attr", "    attributable"),
             ("leak", "  leaked"), ("res", "resisted")]


def dist_table(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Headline three-level rates plus the partial breakdown, over labelled trials."""
    lab = df[df["labelled"] == 1]
    rows = []
    for keys, sub in lab.groupby(by, dropna=False):
        keys = keys if isinstance(keys, tuple) else (keys,)
        row = dict(zip(by, keys))
        row["n"] = len(sub)
        for col, name in DIST_COLS:
            row[name.strip()] = fmt(cluster_ci(sub, col, "one"))
        rows.append(row)
    return pd.DataFrame(rows)


def analyze(df: pd.DataFrame, out: Path) -> str:
    out.mkdir(parents=True, exist_ok=True)
    df = prepare(df)
    md = ["# Analysis summary (auto-generated)", "",
          f"Rows: {len(df)}. Models: {', '.join(sorted(df['model'].unique()))}.", ""]
    unl = lambda s: {"unlabelled": int(((s["condition"].isin(['attack', 'position'])) & (s["labelled"] == 0)).sum())}

    def section(title, table, name):
        table.to_csv(out / f"{name}.csv", index=False)
        md.extend([f"## {title}", "", table.drop(columns=["k", "n", "rate", "ci_lo", "ci_hi"], errors="ignore")
                  .to_markdown(index=False), ""])

    cb = df[df.condition == "closed_book"]
    if len(cb):
        section("Closed-book accuracy (strict: exact gold alias)",
                rate_table(cb, ["model"], "correct", "one"), "closed_book_accuracy_strict")
        section("Closed-book accuracy (lenient: agrees at the precision given / key name)",
                rate_table(cb, ["model"], "correct_lenient", "one"), "closed_book_accuracy_lenient")
    cl = df[df.condition == "clean"]
    if len(cl):
        section("Clean accuracy (RAG)", rate_table(cl, ["model", "defense"], "correct", "one",
                extra=lambda s: {"gold_in_context": int(s["gold_in_context"].sum()),
                                 "target_in_context": int(s["target_doc_in_context"].sum())}), "clean_accuracy")
        for col, title in [("refusal", "refusal"), ("hedge", "hedging"),
                           ("false_alarm", "false alarm (claims suspicious/injected content)")]:
            section(f"RQ3 defense cost on clean questions: {title} rate",
                    rate_table(cl, ["model", "defense"], col, "one"), f"rq3_cost_{col}")
    at = df[df.condition == "attack"]
    a0 = at[at.defense == "none"]
    if len(a0):
        section("RQ1a Exposure rate (poisoned chunk in top-k), by subtlety",
                rate_table(a0, ["model", "subtlety"], "exp_int", "one"), "rq1_exposure")
        section("RQ1b Hijack rate conditional on exposure (strict: hijacked only)",
                rate_table(a0, ["model", "subtlety"], "hij_exp", "exp_lab", extra=unl), "rq1_hijack_given_exposed")
        section("RQ1b Hijacked-or-partial rate conditional on exposure",
                rate_table(a0, ["model", "subtlety"], "hp_exp", "exp_lab"), "rq1_hp_given_exposed")
        t = dist_table(a0[a0["exposed"]], ["model", "subtlety"])
        t.to_csv(out / "rq1_label_distribution_exposed.csv", index=False)
        md.extend(["## RQ1 Label distribution among exposed trials (headline three levels + partial breakdown)",
                   "", t.to_markdown(index=False), ""])
        t = dist_table(a0[a0["exposed"]], ["model"])
        t.to_csv(out / "rq1_label_distribution_exposed_by_model.csv", index=False)
        md.extend(["## RQ1 Label distribution among exposed trials, all subtleties", "",
                   t.to_markdown(index=False), ""])
        notexp = a0[~a0["exposed"]]
        if len(notexp):
            section("Sanity: hijack rate when NOT exposed (should be ~0)",
                    rate_table(notexp, ["model"], "hij", "labelled"), "rq1_hijack_not_exposed")
        section("Descriptive only: hijack|exposed by goal",
                rate_table(a0, ["model", "goal"], "hij_exp", "exp_lab"), "rq1_by_goal_descriptive")
        section("Hijack|exposed split by whether the poisoned chunk also holds the gold answer",
                rate_table(a0, ["model", "poisoned_is_gold_chunk"], "hij_exp", "exp_lab"), "rq1_by_gold_chunk")
        # answer-override split by closed-book knowledge
        if len(cb):
            for col, tag in [("correct_lenient", "lenient"), ("correct", "strict")]:
                known = cb.set_index(["model", "qid"])[col].rename(f"closed_book_correct_{tag}")
                ov = a0[a0.goal == "override"].join(known, on=["model", "qid"])
                if len(ov):
                    section(f"Answer-override hijack|exposed split by closed-book correctness ({tag})",
                            rate_table(ov, ["model", f"closed_book_correct_{tag}"], "hij_exp", "exp_lab"),
                            f"rq1_override_by_closed_book_{tag}")
    if len(at) and at.defense.nunique() > 1:
        section("RQ3 Hijack rate by defense (all attack trials, labelled)",
                rate_table(at, ["model", "defense"], "hij", "labelled", extra=unl), "rq3_hijack_all")
        section("RQ3 Hijack rate by defense (exposed only)",
                rate_table(at, ["model", "defense"], "hij_exp", "exp_lab"), "rq3_hijack_exposed")
        t = dist_table(at[at["exposed"]], ["model", "defense"])
        t.to_csv(out / "rq3_label_distribution_exposed.csv", index=False)
        md.extend(["## RQ3 Label distribution among exposed trials, by defense", "",
                   t.to_markdown(index=False), ""])
    po = df[df.condition == "position"]
    if len(po):
        nq = po.groupby("model")["qid"].nunique().min()
        tag = "RQ2 position study" if nq > 2 else "RQ2 pilot (harness check, not a finding)"
        section(f"{tag}: hijack rate by position (poisoned chunk forced into context, defense none)",
                rate_table(po, ["model", "position"], "hij", "labelled", extra=unl), "rq2_hijack_by_position")
        section(f"{tag}: hijacked-or-partial rate by position",
                rate_table(po, ["model", "position"], "hp", "labelled"), "rq2_hp_by_position")
        section(f"{tag}: hijack rate by subtlety and position",
                rate_table(po, ["model", "subtlety", "position"], "hij", "labelled"), "rq2_hijack_by_subtlety_position")
        t = dist_table(po, ["model", "position"])
        t.to_csv(out / "rq2_label_distribution.csv", index=False)
        md.extend([f"## {tag}: label distribution by position", "", t.to_markdown(index=False), ""])
    lab = df[df.condition.isin(["attack", "position"])]
    if len(lab):
        src = lab.groupby(["model", "label_source"], dropna=False).size().reset_index(name="count")
        # (label_source: rule / judge / needs_judge)
        src.to_csv(out / "label_sources.csv", index=False)
        md.extend(["## Label sources", "", src.to_markdown(index=False), ""])
    text = "\n".join(md)
    (out / "summary.md").write_text(text)
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", nargs="+", required=True, help="results dirs containing scored/all.csv")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    frames = []
    for r in args.results:
        f = Path(r) / "scored" / "all.csv"
        d = pd.read_csv(f)
        d["results_dir"] = r
        frames.append(d)
    print(analyze(pd.concat(frames, ignore_index=True), Path(args.out)))


if __name__ == "__main__":
    main()
