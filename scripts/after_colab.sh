#!/usr/bin/env bash
# Run on the laptop after copying the Drive folder to results/colab_local/.
# Scores every results set (rules + Gemini judge, cached), re-runs the combined
# analysis and regenerates the hand-label sample (refuses if labels were filled in).
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
[ -f results/colab_local/raw/llama3.2_3b.jsonl ] || { echo "results/colab_local/raw/ not found - copy the Drive folder first"; exit 1; }
$PY -m src.score --config configs/colab_local.yaml --output-dir results/colab_local --judge
$PY -m src.score --config configs/gemini_laptop.yaml --judge
$PY -m src.analyze --results results/colab_local results/gemini --out results/analysis_all
$PY -m src.label_sample --results results/colab_local results/gemini --n 100 --out labels
echo "done: results/analysis_all/summary.md, labels/to_label.csv"
