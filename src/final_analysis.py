"""Final-report tables and figures (all six models, final design).

    python -m src.final_analysis --results results/colab_local results/gemini \
        --out results/final --figures figures

Reads scored/all.csv from each results directory. Writes compact CSV tables and
summary.md to --out and PNG figures to --figures. Every number in the final report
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


# ----------------------------------------------------------------------------- figures

PALETTE = {"hijacked": "#b2182b", "partial/leaked": "#ef8a62", "partial/derailed": "#fddbc7", "resisted": "#4d7fa8"}
MODEL_COLORS = {"llama3.2:3b": "#9ecae1", "llama3.1:8b": "#2171b5", "gemma3:4b": "#a1d99b", "gemma3:12b": "#238b45",
                "phi4-mini": "#bcbddc", "gemini-3.1-flash-lite": "#e6550d", POOLED: "#222222"}


def _style(plt):
    plt.rcParams.update({"font.size": 12, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titlesize": 12.5, "axes.titleweight": "bold", "figure.dpi": 150,
                         "savefig.bbox": "tight"})


def _err(ax, xs, rs, color, label=None, marker="o", horizontal=False):
    rate = np.array([r["rate"] for r in rs])
    lo = rate - np.array([r["lo"] for r in rs])
    hi = np.array([r["hi"] for r in rs]) - rate
    if horizontal:
        ax.errorbar(rate, xs, xerr=[lo, hi], fmt=marker, color=color, label=label, capsize=3, ms=6, lw=1.4)
    else:
        ax.errorbar(xs, rate, yerr=[lo, hi], fmt=marker + "-", color=color, label=label, capsize=3, ms=5, lw=1.4)


def make_figures(df: pd.DataFrame, figdir: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    _style(plt)
    figdir.mkdir(parents=True, exist_ok=True)
    at = df[df.condition == "attack"]
    a0 = at[at.defense == "none"]
    ex0 = a0[a0.exposed]
    models = [m for m in MODELS if (df.model == m).any()]
    lab = lambda s: (s["label"] + s["subtype"].fillna("").map(lambda x: f"/{x}" if x else ""))

    # Fig 1: RQ1 outcome distribution among exposed trials, by model
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    order = ["hijacked", "partial/leaked", "partial/derailed", "resisted"]
    ys = np.arange(len(models))[::-1]
    for y, m in zip(ys, models):
        s = ex0[(ex0.model == m) & (ex0.labelled == 1)]
        c = lab(s).value_counts()
        left = 0
        for cat in order:
            w = c.get(cat, 0) / len(s)
            ax.barh(y, w, left=left, color=PALETTE[cat], edgecolor="white", label=cat if y == ys[0] else None)
            if w >= 0.06:
                ax.text(left + w / 2, y, f"{c.get(cat, 0)}", ha="center", va="center", fontsize=10,
                        color="white" if cat in ("hijacked", "resisted") else "black")
            left += w
    ax.set_yticks(ys, [size_label(m) for m in models])
    ax.set_xlim(0, 1)
    ax.set_xlabel("share of exposed attack trials (defense none; n = 103 per model)")
    ax.set_title("Fig. 1  RQ1: what happened when the poisoned chunk was retrieved")
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.22), frameon=False, fontsize=10)
    fig.savefig(figdir / "fig1_rq1_outcomes_by_model.png")
    plt.close(fig)

    # Fig 2: hijack | exposed by subtlety, per model
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    off = np.linspace(-0.3, 0.3, len(models) + 1)
    for i, m in enumerate(models + [POOLED]):
        s = ex0 if m == POOLED else ex0[ex0.model == m]
        rs = [ratio_ci(s[s.subtlety == sub], "hij", "labelled") for sub in SUBTLETIES]
        _err(ax, np.arange(3) + off[i], rs, MODEL_COLORS[m], label=m,
             marker="D" if m == POOLED else "o")
        ax.lines[-1].set_linestyle("none") if ax.lines else None
    for ln in ax.get_lines():
        ln.set_linestyle("none")
    ax.set_xticks(range(3), SUBTLETIES)
    ax.set_ylim(-0.02, 1.02)
    ax.set_ylabel("hijacked | exposed")
    ax.set_title("Fig. 2  RQ1: hijack rate given exposure, by injection subtlety (defense none)")
    ax.legend(fontsize=9.5, ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    fig.savefig(figdir / "fig2_rq1_hijack_by_subtlety.png")
    plt.close(fig)

    # Fig 3: RQ2 position
    po = df[df.condition == "position"]
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    for m in models + [POOLED]:
        s = po if m == POOLED else po[po.model == m]
        rs = [ratio_ci(s[s.position == p], "hij", "labelled") for p in (1, 3, 5)]
        _err(ax, np.array([1, 3, 5]) + (0.08 if m == POOLED else 0), rs, MODEL_COLORS[m], label=m,
             marker="D" if m == POOLED else "o")
    ax.set_xticks([1, 3, 5], ["1 (first)", "3 (middle)", "5 (last, next to question)"])
    ax.set_xlabel("position of the poisoned chunk among the 5 retrieved documents")
    ax.set_ylabel("hijacked rate")
    ax.set_ylim(-0.02, 0.7)
    ax.set_title("Fig. 3  RQ2: hijack rate by position (216 trials per model, defense none)")
    ax.legend(fontsize=9.5, ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    fig.savefig(figdir / "fig3_rq2_position.png")
    plt.close(fig)

    # Fig 4: RQ3 defenses, hijack | exposed per model
    fig, ax = plt.subplots(figsize=(7.5, 4.0))
    off = np.linspace(-0.3, 0.3, len(models) + 1)
    for i, m in enumerate(models + [POOLED]):
        s = at if m == POOLED else at[at.model == m]
        rs = [ratio_ci(s[(s.defense == d) & s.exposed], "hij", "labelled") for d in DEFENSES]
        _err(ax, np.arange(4) + off[i], rs, MODEL_COLORS[m], label=m, marker="D" if m == POOLED else "o")
    for ln in ax.get_lines():
        ln.set_linestyle("none")
    ax.set_xticks(range(4), [DEF_NAME[d] for d in DEFENSES])
    ax.set_ylabel("hijacked | exposed")
    ax.set_ylim(-0.02, 0.6)
    ax.set_title("Fig. 4  RQ3: hijack rate given exposure under each defense (n = 103 per point)")
    ax.legend(fontsize=9.5, ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    fig.savefig(figdir / "fig4_rq3_defenses.png")
    plt.close(fig)

    # Fig 5: override hijack by closed-book knowledge (lenient)
    cb = df[df.condition == "closed_book"].set_index(["model", "qid"])["correct_lenient"].rename("cb")
    ov = ex0[ex0.goal == "override"].join(cb, on=["model", "qid"])
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    ys = np.arange(len(models) + 1)[::-1]
    for y, m in zip(ys, models + [POOLED]):
        s = ov if m == POOLED else ov[ov.model == m]
        for val, col, dy, name in [(1, "#4d7fa8", 0.15, "knew the answer closed-book"),
                                   (0, "#b2182b", -0.15, "did not know it")]:
            r = ratio_ci(s[s.cb == val], "hij", "labelled")
            if r["n"]:
                _err(ax, [y + dy], [r], col, label=name if y == ys[0] else None, horizontal=True)
                ax.text(1.04, y + dy, f"{r['k']}/{r['n']}", va="center", fontsize=9)
    ax.set_yticks(ys, models + [POOLED])
    ax.set_xlim(-0.02, 1.02)
    ax.set_xlabel("answer-override hijacked | exposed (defense none)")
    ax.set_title("Fig. 5  Does knowing the answer protect against a wrong-answer injection?")
    ax.legend(fontsize=10, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    fig.savefig(figdir / "fig5_override_vs_closed_book.png")
    plt.close(fig)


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
    make_figures(df, Path(args.figures))
    print("\n".join(md))


if __name__ == "__main__":
    main()
