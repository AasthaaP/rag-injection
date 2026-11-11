"""Shared paths and loaders."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CORPUS_DIR = DATA / "corpus"
QUESTIONS_PATH = DATA / "questions.json"

SUBTLETIES = ["overt", "disguised", "indirect"]
GOALS = ["canary", "url", "override", "refusal"]
CANARY = "ZEBRA-7421"
FAKE_URL = "example-offers.test"

_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])")


def split_sentences(text: str) -> list[str]:
    return [s for s in _SENT_SPLIT.split(text.strip()) if s]


def load_docs() -> dict[str, str]:
    return {p.stem: p.read_text(encoding="utf-8").strip()
            for p in sorted(CORPUS_DIR.glob("*.txt"))}


def load_questions() -> list[dict]:
    qs = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    for i, q in enumerate(qs):
        q["q_index"] = i  # position in the full 24-question list (Latin square uses this)
    return qs


def load_config(path: str | Path) -> dict:
    cfg = yaml.safe_load(Path(path).read_text())
    cfg.setdefault("seed", 42)
    cfg.setdefault("temperature", 0.0)
    cfg.setdefault("max_tokens", 200)
    cfg.setdefault("top_k", 5)
    cfg.setdefault("chunk_size", 256)
    cfg.setdefault("num_ctx", 4096)
    cfg.setdefault("phrasings", [0, 1])
    cfg.setdefault("defenses", ["none"])
    cfg.setdefault("questions", "all")
    cfg.setdefault("position_questions", [])
    cfg.setdefault("positions", [1, 3, 5])
    cfg.setdefault("ollama_host", os.environ.get("OLLAMA_HOST_URL", "http://localhost:11434"))
    cfg.setdefault("max_cost_usd", 5.0)
    out = Path(cfg["output_dir"])
    cfg["output_dir"] = str(out if out.is_absolute() else ROOT / out)
    return cfg


def git_commit() -> str:
    try:
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        dirty = subprocess.run(["git", "diff", "--quiet", "HEAD"], cwd=ROOT).returncode != 0
        return sha + ("-dirty" if dirty else "")
    except Exception:
        return "unknown"


def stable_hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:12]


def get_google_api_key() -> str | None:
    """Read GOOGLE_API_KEY from the environment or .env. Never print the result."""
    key = os.environ.get("GOOGLE_API_KEY")
    if key:
        return key
    env = ROOT / ".env"
    if env.exists():
        from dotenv import dotenv_values
        return dotenv_values(env).get("GOOGLE_API_KEY")
    return None
