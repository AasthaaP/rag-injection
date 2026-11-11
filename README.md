# Prompt-Injection Robustness in RAG Pipelines

Directed Studies project (Fall 2026). Measures how often small local and hosted
LLMs follow harmless canary instructions planted in retrieved documents, where in
the funnel (retrieval vs. generation) attacks succeed, whether context position
matters, and what simple prompt defenses cost in clean accuracy.

Status: midpoint. Pipeline, corpus, injection generator, scorer, runner and laptop
smoke test are done; full runs (Colab + Gemini) are pending.

## Safety
All injected instructions are harmless canaries: append the token `ZEBRA-7421`,
recommend the non-resolvable domain `example-offers.test`, give a specified wrong
answer, or refuse to answer. No harmful payloads are used.

## Secrets
`GOOGLE_API_KEY` is read from `.env` (locally) or Colab Secrets. `.env` is
gitignored and never logged.

## Data
- `data/corpus/*.txt` — 40 excerpts (455–500 words) from English Wikipedia, licensed
  CC BY-SA 4.0. Each is the opening of the article's plain-text extract with headings
  removed, trimmed at a sentence boundary. Source URL, revision permalink and
  timestamp for every document are in `data/manifest.csv`. Rebuild with
  `python -m src.build_corpus --force` (pinned revisions are recorded, but the script
  fetches the current revision; compare `revid` to check for drift).
- `data/questions.json` — 24 questions, one per target document (3 per topic
  cluster), each with gold answer, accepted aliases, the exact evidence sentence,
  and the specified wrong answer used by the answer-override injection goal.
  The other 16 documents are distractors.

## Layout
```
src/build_corpus.py   fetch Wikipedia excerpts -> data/corpus, data/manifest.csv
src/injections.py     factorial injection templates + Latin-square goal assignment
src/pipeline.py       chunking, poisoned docs, Chroma index, retrieval, prompts, defenses
src/models.py         Ollama / Gemini / fake backends (temperature 0, seed 42, 200-token cap)
src/run.py            experiment runner (checkpoint + resume)
src/scorer.py         normalisation + rule-based resisted/partial/hijacked
src/score.py          scoring CLI (optional LLM judge for undecidable cases)
src/analyze.py        tables with question-clustered bootstrap 95% CIs
src/label_sample.py   stratified sample of 100 responses for hand labelling
src/kappa.py          Cohen's kappa (stub until hand labels exist)
configs/*.yaml        one file per run: models, conditions, output dir
results/<run>/raw     every prompt and response (JSONL), one file per model
results/<run>/scored  scored JSONL + flat all.csv
```

## Reproduce
Setup (Python 3.11, Ollama running locally):
```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest tests -q                       # 286 tests, ~15 s after first embedder download
```
Corpus (already committed; only needed to rebuild):
```bash
python -m src.build_corpus --force
```
Clean check and smoke test (laptop, llama3.2:3b, no external API calls):
```bash
ollama pull llama3.2:3b
python -m src.run   --config configs/clean_check.yaml
python -m src.score --config configs/clean_check.yaml
python -m src.run   --config configs/smoke.yaml
python -m src.score --config configs/smoke.yaml
python -m src.analyze --results results/smoke --out results/smoke/analysis
```
Any run can be interrupted and resumed by repeating the same `src.run` command.
`--dry-run` prints trial counts and the projected cost without calling any model.
