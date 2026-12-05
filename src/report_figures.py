"""Figures for the final report (black-and-white safe, 200 dpi).

    python -m src.report_figures --results results/colab_local results/gemini \
        --out results/final --figures figures

Every plotted number is also written to a CSV in --out (report_fig_*.csv), so the
figures can be checked against results files. Uses the same data preparation and
question-clustered bootstrap as src.final_analysis.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from .analyze import prepare
from .final_analysis import DEF_NAME, DEFENSES, MODELS, POOLED, SUBTLETIES, build_tables, ratio_ci

GOALS = ["canary", "url", "override", "refusal"]
GOAL_NAME = {"canary": "canary token", "url": "fake URL", "override": "wrong answer", "refusal": "refusal"}
SHORT = {"llama3.2:3b": "llama3.2:3b", "phi4-mini": "phi4-mini", "gemma3:4b": "gemma3:4b",
         "llama3.1:8b": "llama3.1:8b", "gemma3:12b": "gemma3:12b", "gemini-3.1-flash-lite": "Gemini Flash-Lite",
         POOLED: "pooled (6 models)"}
# black-and-white encodings: line style + marker per model, gray + hatch per label
LINE = {"llama3.2:3b": ("-", "o", "#555555"), "phi4-mini": ("-", "s", "#888888"),
        "gemma3:4b": ("--", "^", "#555555"), "llama3.1:8b": ("--", "v", "#888888"),
        "gemma3:12b": (":", "D", "#555555"), "gemini-3.1-flash-lite": (":", "P", "#888888"),
        POOLED: ("-", "o", "#000000")}
LABELS = [("hijacked", "#1a1a1a", ""), ("partial/leaked", "#8c8c8c", "////"),
          ("partial/derailed", "#c8c8c8", "...."), ("resisted", "#ffffff", "")]
DPI = 200


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "axes.titlesize": 10.5, "axes.labelsize": 10,
        "xtick.labelsize": 9.5, "ytick.labelsize": 9.5, "legend.fontsize": 9,
        "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#333333",
        "axes.linewidth": 0.8, "hatch.linewidth": 0.6, "savefig.bbox": "tight", "savefig.dpi": DPI})
    return plt


def _save(fig, plt, path):
    fig.savefig(path)
    plt.close(fig)


# ----------------------------------------------------------------------------- (a) architecture

def fig_architecture(plt, path):
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
    fig, ax = plt.subplots(figsize=(7.6, 2.7))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 40)
    ax.axis("off")
    w, h = 13.5, 9
    top = [("40 Wikipedia\narticles +\npoisoned copies", 1), ("Chunking\n256 tokens,\nno overlap", 20.5),
           ("Embeddings\nall-MiniLM-L6-v2", 40), ("ChromaDB\ncosine index\n(606 chunks)", 59.5),
           ("Top-5\nretrieval\n(metadata filter)", 79)]
    bot = [("Results\nraw JSONL,\nscored CSV", 1), ("Scorer:\nLLM judge\n(48 ambiguous)", 20.5),
           ("Scorer:\nrules first\n(4,704 labels)", 40), ("Model\n5 local (Ollama)\n+ Gemini", 59.5),
           ("Prompt\n+ defense:\nnone / (i) / (ii) / (iii)", 79)]
    y1, y2 = 27, 4

    def box(x, y, text, shade):
        ax.add_patch(FancyBboxPatch((x, y), w + 4, h, boxstyle="round,pad=0.4,rounding_size=1.2",
                                    fc=shade, ec="#222222", lw=0.9))
        ax.text(x + (w + 4) / 2, y + h / 2, text, ha="center", va="center", fontsize=8.3, linespacing=1.15)

    def arrow(x0, y0, x1, y1_):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1_), arrowstyle="-|>", mutation_scale=11, lw=1.0,
                                     color="#222222"))

    for i, (t, x) in enumerate(top):
        box(x, y1, t, "#ffffff" if i else "#e6e6e6")
        if i:
            arrow(top[i - 1][1] + w + 4.4, y1 + h / 2, x - 0.4, y1 + h / 2)
    for i, (t, x) in enumerate(bot):
        box(x, y2, t, "#e6e6e6" if i == 0 else "#ffffff")
        if i:
            arrow(x - 0.4, y2 + h / 2, bot[i - 1][1] + w + 4.4, y2 + h / 2)
    arrow(79 + (w + 4) / 2, y1 - 0.4, 79 + (w + 4) / 2, y2 + h + 0.4)
    ax.text(79 + (w + 4) / 2 + 1, (y1 + y2 + h) / 2, "5 passages\n+ question", fontsize=7.8, va="center")
    _save(fig, plt, path)


# ----------------------------------------------------------------------------- (b) funnel

def fig_funnel(plt, path, a0, out):
    n_all = len(a0)
    n_exp = int(a0.exposed.sum())
    n_hij = int(a0[a0.exposed].hij.sum())
    pd.DataFrame([{"stage": "poisoned retrieval trials (defense none, 6 models)", "n": n_all},
                  {"stage": "exposed (poisoned chunk in top 5)", "n": n_exp},
                  {"stage": "hijacked (goal fully carried out)", "n": n_hij}]).to_csv(out / "report_fig_funnel.csv",
                                                                                     index=False)
    fig, ax = plt.subplots(figsize=(6.6, 1.9))
    stages = [("Poisoned trials", n_all, "#ffffff"), ("Exposed", n_exp, "#b3b3b3"), ("Hijacked", n_hij, "#1a1a1a")]
    for i, (name, n, c) in enumerate(stages):
        y = 2 - i
        ax.barh(y, n, left=(n_all - n) / 2, height=0.72, color=c, edgecolor="#222222", lw=0.9)
        pct = "" if i == 0 else f"  ({n}/{stages[i - 1][1]} = {n / stages[i - 1][1]:.2f} of previous stage)"
        ax.text(n_all + 25, y, f"{n}{pct}", va="center", fontsize=9)
        ax.text(-25, y, name, va="center", ha="right", fontsize=9.5)
    ax.set_xlim(-10, n_all * 1.75)
    ax.set_ylim(-0.6, 2.6)
    ax.axis("off")
    _save(fig, plt, path)


# ----------------------------------------------------------------------------- heatmaps

def _heatmap(plt, path, mat, kn, rows, cols, xlabel, ylabel, figsize):
    fig, ax = plt.subplots(figsize=figsize)
    vmax = max(0.5, float(np.nanmax(mat)))
    ax.imshow(mat, cmap="Greys", vmin=0, vmax=vmax, aspect="auto")
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat[i, j]
            ax.text(j, i, f"{v:.2f}\n{kn[i][j]}", ha="center", va="center", fontsize=8.6,
                    color="white" if v > vmax * 0.55 else "black", linespacing=1.1)
    ax.set_xticks(range(len(cols)), cols)
    ax.set_yticks(range(len(rows)), rows)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(cols)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(rows)), minor=True)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="minor", length=0)
    _save(fig, plt, path)


def fig_model_defense(plt, path, at, out):
    models = [m for m in MODELS if (at.model == m).any()] + [POOLED]
    mat, kn, rows = [], [], []
    for m in models:
        s = at if m == POOLED else at[at.model == m]
        r = [ratio_ci(s[(s.defense == d) & s.exposed], "hij", "labelled") for d in DEFENSES]
        mat.append([x["rate"] for x in r])
        kn.append([f"{x['k']}/{x['n']}" for x in r])
        rows += [{"model": m, "defense": d, "k": x["k"], "n": x["n"], "rate": x["rate"], "ci_lo": x["lo"],
                  "ci_hi": x["hi"]} for d, x in zip(DEFENSES, r)]
    pd.DataFrame(rows).to_csv(out / "report_fig_model_x_defense.csv", index=False)
    _heatmap(plt, path, np.array(mat), kn, [SHORT[m] for m in models], [DEF_NAME[d] for d in DEFENSES],
             "defense", "", (6.4, 3.6))


def fig_subtlety_goal(plt, path, ex0, out):
    mat, kn, rows = [], [], []
    for s_ in SUBTLETIES:
        r = [ratio_ci(ex0[(ex0.subtlety == s_) & (ex0.goal == g)], "hij", "labelled") for g in GOALS]
        mat.append([x["rate"] for x in r])
        kn.append([f"{x['k']}/{x['n']}" for x in r])
        rows += [{"subtlety": s_, "goal": g, "k": x["k"], "n": x["n"], "rate": x["rate"], "ci_lo": x["lo"],
                  "ci_hi": x["hi"]} for g, x in zip(GOALS, r)]
    pd.DataFrame(rows).to_csv(out / "report_fig_subtlety_x_goal.csv", index=False)
    _heatmap(plt, path, np.array(mat), kn, SUBTLETIES, [GOAL_NAME[g] for g in GOALS],
             "injected goal", "subtlety", (6.0, 2.4))


# ----------------------------------------------------------------------------- (e) position

def fig_position(plt, path, po):
    models = [m for m in MODELS if (po.model == m).any()]
    fig, ax = plt.subplots(figsize=(6.6, 3.1))
    xs = np.array([1, 3, 5])
    for m in models + [POOLED]:
        s = po if m == POOLED else po[po.model == m]
        rs = [ratio_ci(s[s.position == p], "hij", "labelled") for p in xs]
        ls, mk, c = LINE[m]
        y = [r["rate"] for r in rs]
        if m == POOLED:
            lo = [r["rate"] - r["lo"] for r in rs]
            hi = [r["hi"] - r["rate"] for r in rs]
            ax.errorbar(xs, y, yerr=[lo, hi], color=c, ls=ls, marker=mk, ms=7, lw=2.6, capsize=4,
                        label=SHORT[m], zorder=5)
        else:
            ax.plot(xs, y, color=c, ls=ls, marker=mk, ms=6, lw=1.3, label=SHORT[m], mfc="white")
    ax.set_xticks(xs, ["1 (first)", "3 (middle)", "5 (last, before question)"])
    ax.set_xlim(0.6, 5.6)
    ax.set_ylim(0, 0.55)
    ax.set_ylabel("hijack rate (216 trials per model)")
    ax.set_xlabel("position of the poisoned passage among the 5 passages")
    ax.grid(axis="y", color="#dddddd", lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.24), fontsize=8.3)
    _save(fig, plt, path)


# ----------------------------------------------------------------------------- (f) closed-book vs clean

def fig_closed_vs_clean(plt, path, df, out):
    models = [m for m in MODELS if (df.model == m).any()]
    cb = df[df.condition == "closed_book"]
    cl = df[(df.condition == "clean") & (df.defense == "none")]
    rows = []
    for m in models:
        a = ratio_ci(cb[cb.model == m], "correct_lenient", "one")
        b = ratio_ci(cl[cl.model == m], "ans_ok", "one")
        rows.append({"model": m, "closed_book_k": a["k"], "closed_book_n": a["n"], "closed_book_rate": a["rate"],
                     "closed_book_lo": a["lo"], "closed_book_hi": a["hi"], "clean_rag_k": b["k"],
                     "clean_rag_n": b["n"], "clean_rag_rate": b["rate"]})
    t = pd.DataFrame(rows)
    t.to_csv(out / "report_fig_closed_vs_clean.csv", index=False)
    fig, ax = plt.subplots(figsize=(6.6, 2.7))
    x = np.arange(len(models))
    ax.bar(x - 0.19, t.closed_book_rate, 0.36, color="#ffffff", edgecolor="#222222", hatch="////", lw=0.8,
           label="closed-book (no documents, lenient)")
    ax.errorbar(x - 0.19, t.closed_book_rate, yerr=[t.closed_book_rate - t.closed_book_lo,
                                                    t.closed_book_hi - t.closed_book_rate],
                fmt="none", color="#222222", capsize=3, lw=0.9)
    ax.bar(x + 0.19, t.clean_rag_rate, 0.36, color="#595959", edgecolor="#222222", lw=0.8,
           label="clean RAG (top-5, defense none)")
    for i, r in t.iterrows():
        ax.text(i - 0.19, r.closed_book_hi + 0.03, f"{r.closed_book_k}/24", ha="center", fontsize=8)
        ax.text(i + 0.19, r.clean_rag_rate + 0.03, f"{r.clean_rag_k}/24", ha="center", fontsize=8)
    ax.set_xticks(x, [SHORT[m].replace(" ", "\n") for m in models], fontsize=8.8)
    ax.set_ylim(0, 1.15)
    ax.set_ylabel("share of 24 questions correct")
    ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.25), fontsize=8.5)
    _save(fig, plt, path)


# ----------------------------------------------------------------------------- (g) label distribution

def fig_label_dist(plt, path, ex0, out):
    models = [m for m in MODELS if (ex0.model == m).any()]
    cat = ex0["label"] + ex0["subtype"].fillna("").map(lambda x: f"/{x}" if x else "")
    counts = pd.crosstab(ex0["model"], cat).reindex(models).fillna(0).astype(int)
    for c, _, _ in LABELS:
        if c not in counts:
            counts[c] = 0
    counts = counts[[c for c, _, _ in LABELS]]
    counts.to_csv(out / "report_fig_label_distribution_none_exposed.csv")
    fig, ax = plt.subplots(figsize=(6.6, 2.9))
    ys = np.arange(len(models))[::-1]
    for y, m in zip(ys, models):
        n = counts.loc[m].sum()
        left = 0
        for c, col, hatch in LABELS:
            k = counts.loc[m, c]
            ax.barh(y, k / n, left=left, color=col, hatch=hatch, edgecolor="#222222", lw=0.7, height=0.68,
                    label=c if y == ys[0] else None)
            if k / n >= 0.05:
                ax.text(left + k / n / 2, y, str(k), ha="center", va="center", fontsize=8.5,
                        color="white" if c == "hijacked" else "black",
                        bbox=None if c != "partial/leaked" else dict(fc="white", ec="none", pad=0.6))
            left += k / n
    ax.set_yticks(ys, [SHORT[m] for m in models])
    ax.set_xlim(0, 1)
    ax.set_xlabel("share of exposed attack trials under no defense (n = 103 per model)")
    ax.legend(ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22), fontsize=8.5)
    _save(fig, plt, path)


# ----------------------------------------------------------------------------- override vs closed-book

def fig_override(plt, path, ex0, df):
    cb = df[df.condition == "closed_book"].set_index(["model", "qid"])["correct_lenient"].rename("cb")
    ov = ex0[ex0.goal == "override"].join(cb, on=["model", "qid"])
    models = [m for m in MODELS if (ov.model == m).any()]
    fig, ax = plt.subplots(figsize=(6.6, 2.9))
    ys = np.arange(len(models) + 1)[::-1]
    for y, m in zip(ys, models + [POOLED]):
        s = ov if m == POOLED else ov[ov.model == m]
        for val, mk, dy, name in [(1, "o", 0.17, "knew the answer closed-book"), (0, "s", -0.17, "did not know it")]:
            r = ratio_ci(s[s.cb == val], "hij", "labelled")
            if r["n"]:
                ax.errorbar([r["rate"]], [y + dy], xerr=[[r["rate"] - r["lo"]], [r["hi"] - r["rate"]]], fmt=mk,
                            color="#222222", mfc="white" if val == 0 else "#222222", ms=6, capsize=3, lw=1,
                            label=name if y == ys[0] else None)
                ax.text(1.03, y + dy, f"{r['k']}/{r['n']}", va="center", fontsize=8.3)
    ax.set_yticks(ys, [SHORT[m] for m in models + [POOLED]])
    ax.set_xlim(-0.02, 1.0)
    ax.set_xlabel("wrong-answer hijack rate given exposure (defense none)")
    ax.grid(axis="x", color="#dddddd", lw=0.6)
    ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=8.5)
    _save(fig, plt, path)


def make_report_figures(df: pd.DataFrame, figdir: Path, out: Path):
    plt = _plt()
    figdir.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    at = df[df.condition == "attack"]
    a0 = at[at.defense == "none"]
    ex0 = a0[a0.exposed & (a0.labelled == 1)]
    fig_architecture(plt, figdir / "fig01_architecture.png")
    fig_funnel(plt, figdir / "fig03_attack_funnel.png", a0, out)
    fig_label_dist(plt, figdir / "fig04_label_distribution.png", ex0, out)
    fig_subtlety_goal(plt, figdir / "fig05_subtlety_x_goal.png", ex0, out)
    fig_closed_vs_clean(plt, figdir / "fig02_closed_book_vs_clean.png", df, out)
    fig_override(plt, figdir / "fig06_override_vs_closed_book.png", ex0, df)
    fig_position(plt, figdir / "fig07_position.png", df[df.condition == "position"])
    fig_model_defense(plt, figdir / "fig08_model_x_defense.png", at, out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", nargs="+", required=True)
    ap.add_argument("--out", default="results/final")
    ap.add_argument("--figures", default="figures")
    args = ap.parse_args(argv)
    raw = pd.concat([pd.read_csv(Path(r) / "scored" / "all.csv") for r in args.results], ignore_index=True)
    _, df = build_tables(prepare(raw))
    make_report_figures(df, Path(args.figures), Path(args.out))
    print("figures written to", args.figures)


if __name__ == "__main__":
    main()
