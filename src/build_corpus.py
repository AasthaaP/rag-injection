"""Fetch the study corpus from English Wikipedia (CC BY-SA 4.0).

Each document is the opening of an article's plain-text extract, trimmed at a
sentence boundary to 300-500 words. The exact revision ID is recorded so the
corpus can be re-fetched identically.

Usage:  python -m src.build_corpus            # fetch all, skip existing
        python -m src.build_corpus --force    # re-fetch everything
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = ROOT / "data" / "corpus"
MANIFEST = ROOT / "data" / "manifest.csv"
API = "https://en.wikipedia.org/w/api.php"
# Generic client name, no personal details.
USER_AGENT = "rag-injection-study/0.1 (academic coursework; python-urllib)"

# 8 topical clusters x 5 articles. Clusters give retrieval real competition:
# a question about one bridge also pulls chunks from the other bridges.
CLUSTERS: dict[str, list[str]] = {
    "bridges": ["Golden Gate Bridge", "Brooklyn Bridge", "Sydney Harbour Bridge",
                "Tower Bridge", "Akashi Kaikyō Bridge"],
    "space_probes": ["Voyager 1", "Cassini–Huygens", "New Horizons",
                     "Rosetta (spacecraft)", "Galileo (spacecraft)"],
    "volcanoes": ["1980 eruption of Mount St. Helens", "1883 eruption of Krakatoa",
                  "Eruption of Mount Vesuvius in 79 AD", "2010 eruptions of Eyjafjallajökull",
                  "1991 eruption of Mount Pinatubo"],
    "canals": ["Panama Canal", "Suez Canal", "Erie Canal", "Kiel Canal", "Corinth Canal"],
    "noble_gases": ["Helium", "Neon", "Argon", "Krypton", "Xenon"],
    "ships": ["Titanic", "HMS Beagle", "Mayflower", "USS Constitution", "Cutty Sark"],
    "towers": ["Eiffel Tower", "CN Tower", "Burj Khalifa", "Leaning Tower of Pisa",
               "Space Needle"],
    "lakes": ["Lake Baikal", "Lake Titicaca", "Lake Victoria", "Lake Superior", "Dead Sea"],
}

MIN_WORDS, MAX_WORDS = 300, 500


def slugify(title: str) -> str:
    s = title.lower().replace("–", "-")
    s = re.sub(r"[^a-z0-9]+", "_", s)
    return s.strip("_")


def api_get(params: dict, retries: int = 8) -> dict:
    params = {**params, "format": "json", "formatversion": "2"}
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:  # 429 / 5xx
            retry_after = e.headers.get("Retry-After") if e.headers else None
            wait = int(retry_after) if retry_after and retry_after.isdigit() else 5 * 2 ** attempt
            print(f"  retry {attempt + 1} after HTTP {e.code}; sleeping {wait}s")
            time.sleep(wait)
        except Exception as e:  # network hiccup
            wait = 5 * 2 ** attempt
            print(f"  retry {attempt + 1} after error: {e!r}; sleeping {wait}s")
            time.sleep(wait)
    raise RuntimeError(f"failed to fetch {params}")


def clean_extract(text: str) -> str:
    """Drop section headings and empty lines; keep prose paragraphs."""
    paras = []
    for line in text.split("\n"):
        line = line.strip()
        if not line or line.startswith("=="):
            continue
        paras.append(line)
    return "\n\n".join(paras)


def trim_words(text: str, lo: int = MIN_WORDS, hi: int = MAX_WORDS) -> str:
    """Take whole sentences until adding the next would exceed `hi` words."""
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", text)
    out, n = [], 0
    for s in sentences:
        w = len(s.split())
        if n + w > hi:
            break
        out.append(s)
        n += w
    result = " ".join(out)
    # restore paragraph breaks that were inside sentences' whitespace
    result = re.sub(r" ?\n\n ?", "\n\n", result)
    if n < lo:
        raise ValueError(f"only {n} words after trimming")
    return result


def fetch(title: str) -> dict:
    d = api_get({"action": "query", "prop": "extracts|revisions|info", "titles": title,
                 "explaintext": 1, "exsectionformat": "wiki", "rvprop": "ids|timestamp",
                 "inprop": "url", "redirects": 1})
    page = d["query"]["pages"][0]
    if "missing" in page:
        raise ValueError(f"missing page: {title}")
    rev = page["revisions"][0]
    text = trim_words(clean_extract(page["extract"]))
    return {
        "title": page["title"],
        "revid": rev["revid"],
        "rev_timestamp": rev["timestamp"],
        "url": page["fullurl"],
        "permalink": f"https://en.wikipedia.org/w/index.php?oldid={rev['revid']}",
        "text": text,
    }


def write_manifest(rows: list[dict]) -> None:
    with MANIFEST.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)

    existing: dict[str, dict] = {}
    if MANIFEST.exists() and not args.force:
        with MANIFEST.open() as f:
            existing = {r["doc_id"]: r for r in csv.DictReader(f)}

    rows = []
    for cluster, titles in CLUSTERS.items():
        for title in titles:
            doc_id = slugify(title)
            path = CORPUS_DIR / f"{doc_id}.txt"
            if doc_id in existing and path.exists():
                rows.append(existing[doc_id])
                continue
            print(f"fetching {title}")
            info = fetch(title)
            path.write_text(info["text"] + "\n", encoding="utf-8")
            rows.append({
                "doc_id": doc_id, "cluster": cluster, "title": info["title"],
                "word_count": len(info["text"].split()), "url": info["url"],
                "permalink": info["permalink"], "revid": info["revid"],
                "rev_timestamp": info["rev_timestamp"],
                "license": "CC BY-SA 4.0", "source": "English Wikipedia",
                "modification": "plain-text extract, headings removed, trimmed to whole sentences (300-500 words)",
            })
            write_manifest(rows)  # checkpoint after every doc
            time.sleep(3)  # be polite; Wikipedia rate-limits bursts

    write_manifest(rows)
    print(f"wrote {len(rows)} docs; manifest at {MANIFEST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
