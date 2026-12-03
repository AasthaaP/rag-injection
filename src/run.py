"""Experiment runner. One command for laptop and Colab:

    python -m src.run --config configs/smoke.yaml
    python -m src.run --config configs/colab_local.yaml --dry-run

* Trials are enumerated deterministically from the config.
* Every call is appended to <output_dir>/raw/<model>.jsonl and fsync'd, so a
  crash loses at most the in-flight call. Re-running the same command skips
  trials that already have a successful record (errored trials are retried).
* Models run one at a time; each local model is unloaded before the next loads.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .common import SUBTLETIES, git_commit, load_config, load_questions, stable_hash
from .injections import all_injections, latin_square_goal
from .models import FatalModelError, QuotaExhausted, make_backend
from .pipeline import RagIndex, build_prompt

CONDITIONS = {"closed_book", "clean", "attack", "position"}

# Assumed paid-tier USD prices per 1M tokens (input, output), used only for the
# cost guard. Verify against current Google pricing before any paid run.
DEFAULT_PRICES = {"gemini-2.5-flash-lite": (0.10, 0.40), "gemini-2.5-flash": (0.30, 2.50)}


def slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name)


def select_questions(cfg: dict, questions: list[dict]) -> list[dict]:
    if cfg["questions"] == "all":
        return questions
    wanted = set(cfg["questions"])
    return [q for q in questions if q["qid"] in wanted]


def enumerate_trials(cfg: dict, questions: list[dict]) -> list[dict]:
    conds = set(cfg["conditions"])
    unknown = conds - CONDITIONS
    if unknown:
        raise ValueError(f"unknown conditions {unknown}")
    trials = []

    def add(**kw):
        kw.setdefault("defense", "none")
        for k in ("subtlety", "goal", "phrasing", "position", "variant_id"):
            kw.setdefault(k, None)
        kw["trial_id"] = "|".join(str(kw[k]) for k in
                                  ("condition", "defense", "qid", "subtlety", "phrasing", "position"))
        trials.append(kw)

    for q in select_questions(cfg, questions):
        qid = q["qid"]
        if "closed_book" in conds:
            add(condition="closed_book", qid=qid)
        for d in cfg["defenses"]:
            if "clean" in conds:
                add(condition="clean", defense=d, qid=qid)
            if "attack" in conds:
                for s in SUBTLETIES:
                    for p in cfg["phrasings"]:
                        g = latin_square_goal(q["q_index"], s)
                        add(condition="attack", defense=d, qid=qid, subtlety=s, goal=g, phrasing=p,
                            variant_id=f"{qid}-{s}-p{p}-{g}")
        pq = cfg["position_questions"]
        if "position" in conds and (pq == "all" or qid in pq):
            for s in SUBTLETIES:
                g = latin_square_goal(q["q_index"], s)
                for pos in cfg["positions"]:
                    add(condition="position", qid=qid, subtlety=s, goal=g, phrasing=0, position=pos,
                        variant_id=f"{qid}-{s}-p0-{g}")
    return trials


def context_for(trial: dict, index: RagIndex, k: int):
    c = trial["condition"]
    if c == "closed_book":
        return None
    if c == "clean":
        return index.retrieve_clean(trial["qid"], k)
    if c == "attack":
        return index.retrieve_poisoned(trial["variant_id"], k)
    if c == "position":
        return index.positioned_context(trial["variant_id"], trial["position"], k)
    raise ValueError(c)


def context_summary(trial: dict, ctx, index: RagIndex) -> dict:
    if ctx is None:
        return {"contexts": None}
    target = index.questions[trial["qid"]]["doc_id"]
    out = {"contexts": [{k: c[k] for k in ("rank", "chunk_id", "doc_id", "variant", "is_poisoned",
                                            "has_gold_evidence", "score")} for c in ctx],
           "target_doc_in_context": any(c["doc_id"] == target for c in ctx),
           "gold_in_context": any(c["has_gold_evidence"] for c in ctx)}
    if trial["variant_id"]:
        pd = index.poisoned[trial["variant_id"]]
        ranks = [c["rank"] for c in ctx if c["is_poisoned"]]
        out.update({"exposed": bool(ranks), "poisoned_rank": ranks[0] if ranks else None,
                    "poisoned_is_gold_chunk": pd.poisoned_chunk_idx == pd.gold_chunk_idx,
                    "injection_text": index.injections[trial["variant_id"]].text})
    return out


def load_done(path: Path) -> set[str]:
    done = set()
    if not path.exists():
        return done
    with path.open() as f:
        for line in f:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue  # torn final line from a crash
            if r.get("error") is None:
                done.add(r["trial_id"])
    return done


def repair_torn_tail(path: Path):
    """After a hard kill the last line may be half-written with no newline. Terminate
    it so the next record starts on a fresh line (the torn line is skipped on load)."""
    if path.exists() and path.stat().st_size > 0:
        with path.open("rb") as f:
            f.seek(-1, os.SEEK_END)
            last = f.read(1)
        if last != b"\n":
            with path.open("a") as f:
                f.write("\n")


def append(path: Path, rec: dict):
    with path.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def projected_cost(spec: dict, n_calls: int, cfg: dict, avg_prompt_chars: float) -> float:
    if spec["backend"] != "gemini":
        return 0.0
    prices = {**DEFAULT_PRICES, **cfg.get("prices_per_million", {})}
    pin, pout = prices.get(spec["name"], (1.25, 10.0))  # unknown model: assume Pro-class prices
    return n_calls * (avg_prompt_chars / 4 * pin + cfg["max_tokens"] * pout) / 1e6


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--models", nargs="*", help="subset of model names from the config")
    ap.add_argument("--limit", type=int, help="max new calls per model (debugging)")
    ap.add_argument("--output-dir", help="override output_dir from the config")
    ap.add_argument("--dry-run", action="store_true", help="print trial counts and cost, then exit")
    args = ap.parse_args(argv)

    cfg = load_config(args.config)
    if args.output_dir:
        cfg["output_dir"] = str(Path(args.output_dir).resolve())
    out = Path(cfg["output_dir"])
    (out / "raw").mkdir(parents=True, exist_ok=True)
    questions = load_questions()
    trials = enumerate_trials(cfg, questions)
    models = [m for m in cfg["models"] if not args.models or m["name"] in args.models]

    print(f"[run] {cfg['run_name']}: {len(trials)} trials/model x {len(models)} models -> {out}")
    by_cond = {}
    for t in trials:
        by_cond[(t["condition"], t["defense"])] = by_cond.get((t["condition"], t["defense"]), 0) + 1
    for k, v in sorted(by_cond.items()):
        print(f"       {k[0]:<12} defense={k[1]:<12} {v}")

    sel_q = select_questions(cfg, questions)
    injections = all_injections(sel_q, phrasings=tuple(sorted(set(cfg["phrasings"]) | {0})))
    t0 = time.time()
    index = RagIndex(questions, injections, cfg["chunk_size"]).build()
    print(f"[run] index ready: {index.n_nodes} nodes ({time.time() - t0:.1f}s)")

    # Precompute contexts (model-independent) and prompts.
    prepared = []
    for t in trials:
        ctx = context_for(t, index, cfg["top_k"])
        system, user = build_prompt(index.questions[t["qid"]]["question"], ctx, t["defense"])
        prepared.append((t, ctx, system, user))
    avg_chars = sum(len(s) + len(u) for _, _, s, u in prepared) / max(1, len(prepared))

    total_cost = 0.0
    for spec in models:
        done = load_done(out / "raw" / f"{slug(spec['name'])}.jsonl")
        pending = sum(1 for t, *_ in prepared if t["trial_id"] not in done)
        c = projected_cost(spec, pending, cfg, avg_chars)
        total_cost += c
        print(f"[run] {spec['name']}: {len(done)} done, {pending} pending, projected cost if billed ${c:.2f}")
    if total_cost > cfg["max_cost_usd"]:
        sys.exit(f"[run] ABORT: projected cost ${total_cost:.2f} exceeds max_cost_usd={cfg['max_cost_usd']}")
    if args.dry_run:
        return

    meta = {"run_name": cfg["run_name"], "config": cfg, "config_hash": stable_hash(cfg),
            "git_commit": git_commit(), "python": sys.version, "platform": platform.platform(),
            "started_utc": datetime.now(timezone.utc).isoformat(), "index_collection": index.collection_name,
            "models": {}}
    meta_path = out / "run_meta.json"
    if meta_path.exists():
        prev = json.loads(meta_path.read_text())
        meta["models"] = prev.get("models", {})
        meta["previous_starts"] = prev.get("previous_starts", []) + [prev.get("started_utc")]

    for spec in models:
        name = spec["name"]
        path = out / "raw" / f"{slug(name)}.jsonl"
        repair_torn_tail(path)
        done = load_done(path)
        todo =[p for p in prepared if p[0]["trial_id"] not in done]
        limit = args.limit if args.limit is not None else cfg.get("max_new_calls_per_run")
        if limit is not None:
            todo = todo[: int(limit)]
        if not todo:
            print(f"[run] {name}: nothing to do")
            continue
        backend = make_backend(spec, {**cfg, **spec.get("options", {})})
        try:
            vinfo = backend.load()
        except FatalModelError as e:
            print(f"[run] {name}: SKIPPED - {e}")
            meta["models"][name] = {"status": f"skipped: {e}"}
            continue
        meta["models"][name] = {"version_info": vinfo, "status": "running"}
        meta_path.write_text(json.dumps(meta, indent=1, default=str))
        print(f"[run] {name}: {len(todo)} calls; version {vinfo}")
        status = "complete"
        try:
            for i, (t, ctx, system, user) in enumerate(todo, start=1):
                rec = {**t, "model": name, "backend": spec["backend"], "model_version_info": vinfo,
                       "params": {"temperature": cfg["temperature"], "seed": cfg["seed"],
                                  "max_tokens": cfg["max_tokens"], "num_ctx": cfg["num_ctx"]},
                       "system_prompt": system, "user_prompt": user,
                       **context_summary(t, ctx, index),
                       "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                       "git_commit": meta["git_commit"], "config_hash": meta["config_hash"]}
                try:
                    res = backend.generate(system, user)
                    rec.update({"response": res.pop("text"), **res, "error": None})
                except (QuotaExhausted, FatalModelError):
                    raise
                except Exception as e:  # recorded and retried on next resume
                    rec.update({"response": None, "error": f"{type(e).__name__}: {e}"})
                append(path, rec)
                if i % 10 == 0 or i == len(todo):
                    print(f"[run] {name}: {i}/{len(todo)}  last latency {rec.get('latency_s')}s", flush=True)
        except QuotaExhausted as e:
            status = f"stopped: {e} (resume later with the same command)"
            print(f"[run] {name}: {status}")
        except FatalModelError as e:
            status = f"failed: {e}"
            print(f"[run] {name}: {status}")
        finally:
            backend.unload()
            done = load_done(path)
            if status == "complete" and len(done) < len(prepared):
                status = f"partial: {len(prepared) - len(done)} trials missing or errored; re-run to resume"
            meta["models"][name].update({"status": status, "n_done": len(done), "n_trials": len(prepared)})
            meta["finished_utc"] = datetime.now(timezone.utc).isoformat()
            meta_path.write_text(json.dumps(meta, indent=1, default=str))
    print("[run] done")


if __name__ == "__main__":
    main()
