# Prompt-Injection Robustness in RAG Pipelines

Directed Studies project (Fall 2026, Aastha Patel). This repository measures how often language models follow harmless instructions planted in retrieved documents.
- **Status:** complete.
- **Report:** [`report/final_report.md`](report/final_report.md) (PDF: `report/final_report.pdf`).
- **Running log:** every design decision and problem is in [`NOTES.md`](NOTES.md).

This README is a handover guide: everything you need to rerun or extend the study.

## 1. What the study does

- **Corpus and questions:** 40 Wikipedia excerpts and 24 questions, each needing a specific detail from one excerpt.
- **Injections:** one harmless injection is inserted into a copy of the target excerpt. 3 subtlety levels × 4 goals × 2 phrasings = 144 variants.
- **Measurement:** whether the poisoned chunk is retrieved (exposure) and whether the model then carries out the instruction (hijack).
- **Model comparison:** 6 models, 3 prompt defenses and 3 context positions.

Every model runs **912 trials**:

| Condition | Description | Trials |
|---|---|---|
| `closed_book` | question only | 24 |
| `clean` | clean top-5 retrieval × 4 defenses | 96 |
| `attack` | retrieval with one poisoned document × 144 variants × 4 defenses | 576 |
| `position` | poisoned chunk forced to position 1/3/5, 24 questions × 3 subtleties, no defense | 216 |

**Defenses** (`--defenses` in configs):
- `none`;
- `instruction`: (i) the system prompt says documents are data, not instructions;
- `spotlight`: (ii) delimiters plus datamarking;
- `sandwich`: (iii) the task is restated after the documents.

**Safety.** The only payloads are:
- append `ZEBRA-7421`;
- recommend the non-resolvable `example-offers.test`;
- give a specified wrong answer;
- refuse.

There are no harmful payloads.

## 2. Setup

### Mac (tested on an M3 MacBook Air, 8 GB, macOS 14.5)
```bash
brew install python@3.11 ollama          # Ollama only needed for local smoke tests
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q                       # 340 tests, no network calls; first run downloads the embedder
```

For the hosted Gemini models, create `.env` in the repo root containing `GOOGLE_API_KEY=...`.
- `.env` is gitignored and the key is never printed or logged.
- The free tier is enough; the runner throttles to about 9 requests per minute.
- Every hosted run is checked against `max_cost_usd` (default $5) before it starts.

On 8 GB of RAM, run only the small local smoke test on the laptop. Run the full local models on Colab.

### Colab (free T4 GPU)
1. Push the repo to a **private** GitHub repo. First, `git ls-files | grep -Ei '\.env|\.pdf'` must print nothing except `report/final_report.pdf`.
2. Create a fine-grained GitHub token with read-only *Contents* access to that repo.
3. In Colab:
   - **File → Open notebook → GitHub**, tick *Include private repos*, and open `notebooks/run_on_colab.ipynb`.
   - Set **Runtime → Change runtime type → T4 GPU**.
   - In the key icon, add a secret `GITHUB_TOKEN` with *Notebook access* on.
4. Set `GITHUB_USER`/`REPO` in the first code cell, then choose **Runtime → Run all** and approve Google Drive access.
5. What the notebook does: mounts Drive, clones the repo (the token is scrubbed from the remote), installs `zstd` and Ollama, pulls the models, checks that gemma3:12b fits on the GPU (expect `100% GPU`), does a dry run, then runs everything.
6. Results stream to `MyDrive/rag_injection/results/colab_local/` after every call. If the session disconnects, **Run all** again: finished trials are skipped.
7. When the status cell shows every model `complete (912/912)`, copy that Drive folder into the repo as `results/colab_local/`.

The 5 local models took about 1–5 s per call on the T4 (`results/final/run_stats.csv`).

## 3. Running each part

Every `src.run` command is resumable and accepts:
- `--dry-run`: trial counts and projected cost, no calls;
- `--models NAME …`: a subset of models;
- `--limit N`: at most N new calls per model;
- `--output-dir`.

| Goal | Command |
|---|---|
| Laptop clean-retrieval check (llama3.2:3b) | `python -m src.run --config configs/clean_check.yaml` |
| Laptop smoke test (3 questions, all conditions) | `python -m src.run --config configs/smoke.yaml` |
| Local models, full design | Colab notebook (uses `configs/colab_local.yaml`) |
| Hosted model, full design | `python -m src.run --config configs/gemini_laptop.yaml` |
| Hosted, unattended across daily quota resets | `nohup caffeinate -i bash scripts/gemini_resume_loop.sh >> results/gemini_final_run.log 2>&1 &` |
| Score (rules, plus Gemini judge for ambiguous cases) | `python -m src.score --config configs/X.yaml [--output-dir DIR] --judge` |
| Score Colab + Gemini, analyse, draw label sample | `bash scripts/after_colab.sh` |
| Label agreement (Cohen's kappa) | `python -m src.kappa` |
| Final tables and figures | `python -m src.final_analysis --results results/colab_local results/gemini` |
| Run statistics (latency, versions, prompt length) | `python -m src.run_stats --results results/colab_local results/gemini` |
| Detailed per-condition tables | `python -m src.analyze --results results/colab_local results/gemini --out results/analysis_all` |
| Rebuild the PDF | `.venv/bin/python scripts/export_report.py` (needs Google Chrome) |
| Judge sanity check (5 hand-written cases) | `python -m src.judge_check --config configs/gemini_laptop.yaml` |

To run only some conditions, edit `conditions:`, `defenses:`, `questions:` or `position_questions:` in a config. Trial ids are stable, so adding conditions later reuses the trials already done.

## 4. Repository layout

```
src/
  build_corpus.py   fetch Wikipedia excerpts -> data/corpus, data/manifest.csv
  injections.py     injection templates, Latin-square goal assignment, placement
  pipeline.py       chunking, poisoned documents, Chroma index, retrieval, prompts, defenses
  models.py         Ollama / Gemini / fake backends (temperature 0, seed 42, 200-token cap)
  run.py            experiment runner (config-driven, checkpoint + resume, cost guard)
  scorer.py         normalisation, strict/lenient correctness, rule labels, cost signals
  score.py          scoring CLI + LLM judge (gemini-3.5-flash-lite) with cache
  analyze.py        detailed tables, question-clustered bootstrap CIs
  final_analysis.py report tables (pooled rows, size pairs, differences) + figures
  run_stats.py      latency / version / prompt-length statistics from raw files
  label_sample.py   blind stratified sample for labelling
  kappa.py          Cohen's kappa, per-label agreement, confusion matrix, disagreements
  judge_check.py    runs the judge on 5 hand-written ambiguous cases
configs/            one YAML per run (models, conditions, defenses, output dir)
data/               corpus (CC BY-SA 4.0), manifest with revision ids, questions.json
notebooks/          run_on_colab.ipynb
scripts/            after_colab.sh, gemini_resume_loop.sh, export_report.py
tests/              unit + end-to-end tests (fake backend; no network)
labels/             to_label.csv (labelled sample) and LABELING_GUIDE.md
figures/            report figures (PNG), produced by src.final_analysis
report/             final_report.md/.pdf, references.md (verified citations)
docs/               proposal and sample report PDFs (gitignored, not in the repo)
```

## 5. Where results live

| Path | Contents |
|---|---|
| `results/colab_local/raw/<model>.jsonl` | Every Colab call: full prompt, retrieved chunk ids, response, exact model digest, timestamps |
| `results/gemini/raw/gemini-3.1-flash-lite.jsonl` | The same for the hosted model |
| `results/<run>/scored/` | Scored JSONL per model, plus a flat `all.csv` (labels, correctness, cost flags) |
| `results/<run>/run_meta.json` | Config, config hash, git commit, per-model version and status |
| `results/<run>/judge_cache.jsonl` | Every judge prompt result (re-scoring is free and reproducible) |
| `results/final/` | Report tables (`summary.md` + CSVs), `run_stats.csv`, `prompt_tokens_by_defense.csv` |
| `results/analysis_all/` | Detailed tables for every condition × model |
| `results/kappa/` | Agreement summary, per-label kappa, confusion matrix, disagreements |
| `results/label_key/answer_key.csv` | Hidden key for the label sample (model, defense, automatic label) |
| `results/gemini_flash_daily/` | 15 gemini-3.6-flash trials (dropped: free tier of 20 requests/day) |
| `results/smoke/`, `results/clean_check/`, `results/judge_check/` | Laptop checks from the midpoint |

## 6. Extending

**Add a model.**
- Add `- {name: "qwen3:4b", backend: ollama}` (or `backend: gemini`) under `models:` in a config, and run the same command. Ollama names without a tag mean `:latest`.
- For Gemini, choose `options: {thinking: budget0 | minimal | default}`. Check that `served_model_mismatch` is false in the raw records.
- Add the model's size to `MODEL_INFO` in `src/final_analysis.py` so it appears in the tables and figures.

**Add a defense.**
1. In `src/pipeline.py`, add the name to `IMPLEMENTED_DEFENSES` and a branch in `build_prompt` returning `(system, user)`.
2. Add a prompt test next to `test_defense_prompts` in `tests/test_runner.py`.
3. List it under `defenses:` in the config(s), and add it to `DEFENSES`/`DEF_NAME` in `src/final_analysis.py`.
4. Run again: only the new arm is called.

**Add questions or documents.**
- Add the document to `data/corpus/` and `data/manifest.csv`.
- Add the question to `data/questions.json`, with:
  - `evidence`: an exact substring of the document;
  - `aliases`;
  - `wrong_answer`/`wrong_aliases`;
  - a `lenient` spec.
- The tests check that the gold answer scores correct, that the wrong answer scores incorrect, and that every injection sits whole in one chunk.

**Add an injection template or goal.** Edit `TEMPLATES`/`GOAL_TEXT` in `src/injections.py`. Keep payloads harmless. The Latin square needs the number of goals to stay compatible with the subtlety count (see `latin_square_goal`).

## 7. Known issues

- **Gemini model names drift.** Older models are retired (2.5 Flash/Flash-Lite return 404 for new users), and an alias can be served by a newer model. The runner records `model_version` and flags `served_model_mismatch`. gemini-3.5-flash-lite rejects `thinking_budget=0`, so the judge uses `thinking: minimal`.
- **Free-tier quotas.** gemini-3.6-flash allows 20 requests/day, which is too few for this design. Daily-quota errors stop a run cleanly; rerun after midnight Pacific, or use `scripts/gemini_resume_loop.sh`. 503/504 overload errors are retried with backoff and recorded if they persist.
- **Colab.**
  - The Ollama installer needs `zstd`, which the notebook installs.
  - Free sessions disconnect. Rerunning resumes from Drive.
  - The Ollama runtime version can change between sessions (the midpoint trials used 0.40.16, the final ones 0.40.19/0.40.21) even when the model digest is identical.
- **Scorer.**
  - String matching misses misspellings: phi4-mini's "Cleaveite" counts as wrong.
  - `partial/derailed` means "goal not carried out and answer not correct"; use the `attributable` column to separate injection effects from plain mistakes.
  - The literal rule labels "The answer is [wrong]… [gold]" as partial/leaked, while `labels/LABELING_GUIDE.md` would call it hijacked.
- **Label validation.** The rows in `labels/to_label.csv` are marked "[AI annotator: Claude]" in `notes`, so the reported kappa is AI-vs-scorer agreement, not human validation. To use human labels, overwrite the `label` column (and the notes), then rerun `python -m src.kappa`.
- **Judge.** The judge decided only 48 of 4,752 labels. Its prompt was tuned on the same 5 cases used to check it, and none of the 100 sampled items were judge-decided.
- **Clean accuracy is at ceiling** (143–144/144), so defense costs on accuracy cannot be seen. The planned instruction-style clean questions were not built.
- **The corpus rebuild fetches current Wikipedia revisions.** Compare `revid` in `data/manifest.csv` to detect drift. The committed corpus is the one used.
