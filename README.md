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

## Putting the repo on GitHub (private)
1. On github.com: **New repository** → name it (e.g. `rag-injection-study`) → choose
   **Private** → do *not* add a README, .gitignore or licence (the repo already has them).
2. Check nothing secret is tracked. This must print nothing:
   ```bash
   git ls-files | grep -Ei '\.env|\.pdf'
   ```
3. Authenticate for pushing. Easiest: `brew install gh && gh auth login` (choose HTTPS,
   log in through the browser). Alternative: create a fine-grained token (GitHub →
   Settings → Developer settings → Fine-grained tokens) limited to this repository with
   *Contents: Read and write*, and paste it when git asks for a password.
4. Push:
   ```bash
   git remote add origin https://github.com/<your-username>/rag-injection-study.git
   git push -u origin main
   ```
5. For Colab, create a **second** fine-grained token limited to this repository with
   *Contents: Read-only*. You will store it as a Colab secret; it never goes in the repo.

## Running the local models on Colab
1. Open https://colab.research.google.com → **File → Open notebook → GitHub** tab →
   tick *Include private repos* → authorise → pick `notebooks/run_on_colab.ipynb`.
   (Or download the .ipynb and use **File → Upload notebook**.)
2. **Runtime → Change runtime type → T4 GPU** → Save.
3. Click the **key icon** in the left sidebar → **Add new secret** → name `GITHUB_TOKEN`,
   value = the read-only token → switch on *Notebook access*.
4. In the first code cell set `GITHUB_USER` (and `REPO` if you used another name).
5. **Runtime → Run all**. Approve the Google Drive permission prompt when it appears.
   Cell 6's dry run should show 912 trials per model x 5 models, and for each model how
   many are already done (the midpoint's 378 are reused; phi4-mini starts from 0).
   Cell 5b should show gemma3:12b at `100% GPU`.
6. Results stream to `MyDrive/rag_injection/results/colab_local/` and are checkpointed
   after every call. If the session disconnects or hits its time limit, reconnect and
   **Run all** again: finished trials are skipped.
7. When cell 7 shows every model as `complete`, download that Drive folder into the
   repo at `results/colab_local/` and score it on the laptop:
   ```bash
   bash scripts/after_colab.sh    # judge-score Colab + Gemini results, analysis, label sample
   ```

## Hosted (Gemini) models, from the laptop
```bash
python -m src.run   --config configs/gemini_laptop.yaml --dry-run   # counts + cost cap check
python -m src.run   --config configs/gemini_laptop.yaml             # resumable; rerun next day if the daily cap stops it
python -m src.score --config configs/gemini_laptop.yaml --judge
```
gemini-3.6-flash is limited to 20 free requests/day, so it has its own config that makes
at most 20 new calls per invocation. Run this once a day until it reports 378 done:
```bash
python -m src.run --config configs/gemini_flash_daily.yaml
```
