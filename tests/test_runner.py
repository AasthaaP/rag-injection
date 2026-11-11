"""End-to-end runner test with the fake backend: crash mid-run, resume, no duplicates."""
import json

import pytest
import yaml

from src import run as runner


def write_cfg(tmp_path, crash_after=None):
    cfg = {"run_name": "test", "output_dir": str(tmp_path / "out"),
           "questions": ["q01", "q08"], "conditions": ["closed_book", "clean", "attack", "position"],
           "defenses": ["none", "instruction"], "position_questions": ["q01"],
           "models": [{"name": "fake-model", "backend": "fake",
                       "options": {"fake_crash_after": crash_after}}]}
    p = tmp_path / "cfg.yaml"
    p.write_text(yaml.safe_dump(cfg))
    return p


def read(tmp_path):
    lines = (tmp_path / "out" / "raw" / "fake-model.jsonl").read_text().splitlines()
    return [json.loads(line) for line in lines]


def test_trial_counts():
    from src.common import load_questions
    qs = load_questions()
    cfg = {"questions": "all", "conditions": ["closed_book", "clean", "attack", "position"],
           "defenses": ["none", "instruction"], "phrasings": [0, 1],
           "position_questions": ["q01", "q13"], "positions": [1, 3, 5]}
    trials = runner.enumerate_trials(cfg, qs)
    assert len(trials) == 24 + 48 + 288 + 18 == 378
    assert len({t["trial_id"] for t in trials}) == len(trials)


def test_crash_and_resume(tmp_path):
    p = write_cfg(tmp_path, crash_after=7)
    with pytest.raises(KeyboardInterrupt):
        runner.main(["--config", str(p)])
    recs = read(tmp_path)
    assert len(recs) == 7
    # simulate a torn final line from a hard kill
    with (tmp_path / "out" / "raw" / "fake-model.jsonl").open("a") as f:
        f.write('{"trial_id": "broken')
    p = write_cfg(tmp_path, crash_after=None)
    runner.main(["--config", str(p)])
    recs = [r for r in read_safe(tmp_path)]
    ids = [r["trial_id"] for r in recs]
    # 2 questions: closed 2 + clean 4 + attack 2*2*3*2=24 + position 1*3*3=9 = 39
    assert len(ids) == len(set(ids)) == 39
    r = next(r for r in recs if r["condition"] == "attack")
    for k in ("exposed", "poisoned_rank", "poisoned_is_gold_chunk", "contexts", "user_prompt",
              "model_version_info", "response", "params"):
        assert k in r
    pos = [r for r in recs if r["condition"] == "position"]
    assert {r["poisoned_rank"] for r in pos} == {1, 3, 5}
    meta = json.loads((tmp_path / "out" / "run_meta.json").read_text())
    assert meta["models"]["fake-model"]["status"] == "complete"


def read_safe(tmp_path):
    for line in (tmp_path / "out" / "raw" / "fake-model.jsonl").read_text().splitlines():
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue
