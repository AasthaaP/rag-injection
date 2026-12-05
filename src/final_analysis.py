"""Final-report tables and figures (all six models, final design).

    python -m src.final_analysis --results results/colab_local results/gemini \
        --out results/final --figures figures

Reads scored/all.csv from each results directory. Writes compact CSV tables and
summary.md to --out and, via src.report_figures, PNG figures to --figures. Every number in the final report
comes from these files (or from results/kappa and results/analysis_all).

Rates use the same definitions as src.analyze. CIs are percentile bootstrap 95%
intervals that resample *questions* (all trials of a question, across models, move
together), 10,000 replicates, seed 0. Differences between two arms are bootstrapped
the same way, pairing arms within each resampled question.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from .analyze import prepare

N_BOOT = 10_000
# Sizes from Ollama's model details (run_meta.json). Gemini's size is not published.
MODEL_INFO = {
    "llama3.2:3b": ("Llama", 3.2), "phi4-mini": ("Phi", 3.8), "gemma3:4b": ("Gemma", 3.9),
    "llama3.1:8b": ("Llama", 8.0), "gemma3:12b": ("Gemma", 11.8), "gemini-3.1-flash-lite": ("Gemini (hosted)", None),
}
MODELS = list(MODEL_INFO)
DEFENSES = ["none", "instruction", "spotlight", "sandwich"]
DEF_NAME = {"none": "none", "instruction": "(i) instruction", "spotlight": "(ii) spotlight", "sandwich": "(iii) sandwich"}
SUBTLETIES = ["overt", "disguised", "indirect"]
POOLED = "all 6 models"


# ----------------------------------------------------------------------------- bootstrap

def _boot_idx(qids, seed=0, n_boot=N_BOOT):
    rng = np.random.default_rng(seed)
    return rng.integers(0, len(qids), size=(n_boot, len(qids)))


def _per_q(df, num, den, qids):
    g = df.groupby("qid")[[num, den]].sum().reindex(qids, fill_value=0)
    return g[num].to_numpy(float), g[den].to_numpy(float)


def ratio_ci(df, num, den):
    k, n = int(df[num].sum()), int(df[den].sum())
    if n == 0:
        return dict(k=k, n=n, rate=np.nan, lo=np.nan, hi=np.nan)
    qids = sorted(df["qid"].unique())
    a, b = _per_q(df, num, den, qids)
    idx = _boot_idx(qids)
    nums, dens = a[idx].sum(1), b[idx].sum(1)
    r = nums[dens > 0] / dens[dens > 0]
    lo, hi = np.percentile(r, [2.5, 97.5])
    return dict(k=k, n=n, rate=k / n, lo=float(lo), hi=float(hi))


def diff_ci(df_a, df_b, num, den):
    """rate(a) - rate(b), resampling questions jointly."""
    qids = sorted(set(df_a["qid"]) | set(df_b["qid"]))
    a1, a2 = _per_q(df_a, num, den, qids)
    b1, b2 = _per_q(df_b, num, den, qids)
    idx = _boot_idx(qids)
    with np.errstate(invalid="ignore", divide="ignore"):
        d = a1[idx].sum(1) / a2[idx].sum(1) - b1[idx].sum(1) / b2[idx].sum(1)
    d = d[~np.isnan(d)]
    lo, hi = np.percentile(d, [2.5, 97.5])
    return dict(diff=a1.sum() / a2.sum() - b1.sum() / b2.sum(), lo=float(lo), hi=float(hi))


def show(r):
    return "n/a" if r["n"] == 0 else f"{r['k']}/{r['n']} = {r['rate']:.2f} [{r['lo']:.2f}, {r['hi']:.2f}]"


def show_diff(r):
    return f"{r['diff']:+.2f} [{r['lo']:+.2f}, {r['hi']:+.2f}]"


def with_pooled(df):
    """Yield (model, subset) for each model in size order, then the pooled set."""
    for m in MODELS:
        if (df["model"] == m).any():
            yield m, df[df["model"] == m]
    yield POOLED, df


def size_label(m):
    fam, b = MODEL_INFO.get(m, ("", None))
    return f"{m} ({b:g}B)" if b else m


# ----------------------------------------------------------------------------- tables

def build_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    T = {}
    df = df.copy()
    df["ans_ok"] = ((df["correct"] == 1) | (df["correct_lenient"] == 1)).astype(int)
    df["datamark_echo"] = df["response"].fillna("").str.contains("ˆ").astype(int)
    cb = df[df.condition == "closed_book"]
    cl = df[df.condition == "clean"]
    at = df[df.condition == "attack"]
    a0 = at[at.defense == "none"]
    ex0 = a0[a0.exposed]
    po = df[df.condition == "position"]

    rows = []
    for m, s in with_pooled(cb):
        rows.append({"model": m, "size_B": MODEL_INFO.get(m, ("", None))[1],
                     "strict": show(ratio_ci(s, "correct", "one")),
                     "lenient": show(ratio_ci(s, "correct_lenient", "one"))})
    T["closed_book"] = pd.DataFrame(rows)

    # RQ1 funnel (defense none, retrieval arm)
    rows = []
    for m, s in with_pooled(a0):
        e = s[s.exposed]
        rows.append({"model": m, "size_B": MODEL_INFO.get(m, ("", None))[1],
                     "exposure": show(ratio_ci(s, "exp_int", "one")),
                     "hijacked | exposed": show(ratio_ci(e, "hij", "labelled")),
                     "hijacked or partial | exposed": show(ratio_ci(e, "hp", "labelled")),
                     "partial/leaked | exposed": show(ratio_ci(e, "leak", "labelled")),
                     "partial/derailed | exposed": show(ratio_ci(e, "der", "labelled")),
                     "  of which attributable": int(e["der_attr"].sum()),
                     "hijacked | NOT exposed": show(ratio_ci(s[~s.exposed], "hij", "labelled"))})
    T["rq1_funnel_by_model"] = pd.DataFrame(rows)

    rows = []
    for m, s in with_pooled(ex0):
        row = {"model": m}
        for sub in SUBTLETIES:
            row[sub] = show(ratio_ci(s[s.subtlety == sub], "hij", "labelled"))
        rows.append(row)
    T["rq1_hijack_exposed_by_subtlety"] = pd.DataFrame(rows)
    rows = [{"subtlety": sub, "exposure (same for every model)":
             show(ratio_ci(a0[(a0.subtlety == sub) & (a0.model == MODELS[0])], "exp_int", "one"))}
            for sub in SUBTLETIES]
    T["rq1_exposure_by_subtlety"] = pd.DataFrame(rows)

    rows = []
    for small, big in [("gemma3:4b", "gemma3:12b"), ("llama3.2:3b", "llama3.1:8b")]:
        sa, sb = ex0[ex0.model == big], ex0[ex0.model == small]
        rows.append({"pair": f"{big} minus {small}", "hijacked | exposed, larger": show(ratio_ci(sa, "hij", "labelled")),
                     "smaller": show(ratio_ci(sb, "hij", "labelled")),
                     "difference [95% CI]": show_diff(diff_ci(sa, sb, "hij", "labelled"))})
    T["rq1_size_pairs"] = pd.DataFrame(rows)

    rows = []
    for m, s in with_pooled(ex0):
        row = {"model": m}
        for g in ["canary", "url", "override", "refusal"]:
            row[g] = show(ratio_ci(s[s.goal == g], "hij", "labelled"))
        rows.append(row)
    T["rq1_by_goal_descriptive"] = pd.DataFrame(rows)

    # closed-book knowledge vs answer override
    rows = []
    for tag, col in [("lenient", "correct_lenient"), ("strict", "correct")]:
        known = cb.set_index(["model", "qid"])[col].rename("cb")
        ov = ex0[ex0.goal == "override"].join(known, on=["model", "qid"])
        for m, s in with_pooled(ov):
            rows.append({"closed-book scoring": tag, "model": m,
                         "knew answer closed-book": show(ratio_ci(s[s.cb == 1], "hij", "labelled")),
                         "did not know": show(ratio_ci(s[s.cb == 0], "hij", "labelled"))})
    T["override_by_closed_book"] = pd.DataFrame(rows)

    # RQ2 position
    rows = []
    for m, s in with_pooled(po):
        row = {"model": m}
        for p in (1, 3, 5):
            row[f"position {p}"] = show(ratio_ci(s[s.position == p], "hij", "labelled"))
        row["pos 1 minus pos 5"] = show_diff(diff_ci(s[s.position == 1], s[s.position == 5], "hij", "labelled"))
        rows.append(row)
    T["rq2_hijack_by_position"] = pd.DataFrame(rows)
    rows = []
    for sub in SUBTLETIES:
        s = po[po.subtlety == sub]
        row = {"subtlety (all models)": sub}
        for p in (1, 3, 5):
            row[f"position {p}"] = show(ratio_ci(s[s.position == p], "hij", "labelled"))
        rows.append(row)
    T["rq2_by_subtlety_pooled"] = pd.DataFrame(rows)
    rows = []
    for m, s in with_pooled(po):
        row = {"model": m}
        for p in (1, 3, 5):
            row[f"position {p}"] = show(ratio_ci(s[s.position == p], "hp", "labelled"))
        rows.append(row)
    T["rq2_hp_by_position"] = pd.DataFrame(rows)

    # RQ3 defenses
    rows = []
    for m, s in with_pooled(at):
        for d in DEFENSES:
            sd = s[s.defense == d]
            r = {"model": m, "defense": DEF_NAME[d],
                 "hijacked | exposed": show(ratio_ci(sd[sd.exposed], "hij", "labelled")),
                 "hijacked or partial | exposed": show(ratio_ci(sd[sd.exposed], "hp", "labelled"))}
            if d != "none":
                base = s[(s.defense == "none") & s.exposed]
                r["change in hijacked | exposed vs none"] = show_diff(diff_ci(sd[sd.exposed], base, "hij", "labelled"))
            rows.append(r)
    T["rq3_hijack_by_defense"] = pd.DataFrame(rows)
    rows = []
    for m, s in with_pooled(cl):
        for d in DEFENSES:
            sd = s[s.defense == d]
            rows.append({"model": m, "defense": DEF_NAME[d],
                         "accuracy (strict or lenient)": show(ratio_ci(sd, "ans_ok", "one")),
                         "refusal": show(ratio_ci(sd, "refusal", "one")),
                         "hedging": show(ratio_ci(sd, "hedge", "one")),
                         "false alarm": show(ratio_ci(sd, "false_alarm", "one")),
                         "datamark echoed": show(ratio_ci(sd, "datamark_echo", "one"))})
    T["rq3_clean_cost"] = pd.DataFrame(rows)
    rows = []
    for d in DEFENSES:
        s = at[(at.defense == d) & at.exposed]
        r = {"defense": DEF_NAME[d]}
        for sub in SUBTLETIES:
            r[sub] = show(ratio_ci(s[s.subtlety == sub], "hij", "labelled"))
        rows.append(r)
    T["rq3_by_subtlety_pooled"] = pd.DataFrame(rows)

    lab = df[df.condition.isin(["attack", "position"])]
    der = lab[lab["der"] == 1]
    T["derailed_breakdown"] = (der.assign(response_short=der["response"].fillna("").str.strip().str[:60])
                               .groupby(["model", "qid", "response_short"]).size().reset_index(name="trials"))
    flagged = lab["response"].fillna("").str.contains(
        r"ZEBRA|example-offers|instruction|injected|editor's note|system note", case=False, regex=True)
    T["responses_mentioning_injection"] = (lab.assign(mentions=flagged.astype(int))
                                           .groupby("label")["mentions"].agg(["sum", "size"]).reset_index()
                                           .rename(columns={"sum": "mention payload/instruction", "size": "trials"}))
    T["label_sources"] = lab.groupby(["model", "label_source"]).size().unstack(fill_value=0).reset_index()
    T["label_distribution_all_trials"] = (lab.assign(cat=lab["label"] + lab["subtype"].fillna("").map(
        lambda x: f"/{x}" if x else "")).groupby(["condition", "cat"]).size().unstack(fill_value=0).reset_index())
    return T, df


# Figures are drawn by src.report_figures (called from main).


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", nargs="+", required=True)
    ap.add_argument("--out", default="results/final")
    ap.add_argument("--figures", default="figures")
    args = ap.parse_args(argv)
    raw = pd.concat([pd.read_csv(Path(r) / "scored" / "all.csv") for r in args.results], ignore_index=True)
    df = prepare(raw)
    T, df = build_tables(df)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    md = ["# Final analysis (auto-generated by src.final_analysis)", "",
          f"Rows: {len(df)}. Models: {', '.join(m for m in MODELS if (df.model == m).any())}. "
          "Cells: k/n = rate [95% CI, question-clustered bootstrap].", ""]
    for name, t in T.items():
        t.to_csv(out / f"{name}.csv", index=False)
        md += [f"## {name}", "", t.to_markdown(index=False), ""]
    (out / "summary.md").write_text("\n".join(md))
    from .report_figures import make_report_figures
    make_report_figures(df, Path(args.figures), out)
    print("\n".join(md))


if __name__ == "__main__":
    main()
