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
$PY -m src.label_sample --results results/colab_local results/gemini --n 100 --out labels \
  || echo "label sample kept (labels already filled in)"
$PY -m src.final_analysis --results results/colab_local results/gemini --out results/final --figures figures
$PY -m src.run_stats --results results/colab_local results/gemini --out results/final
$PY -m src.kappa > /dev/null || echo "kappa skipped (labels not filled in yet)"
echo "done: results/final/, results/analysis_all/, figures/, labels/to_label.csv"
