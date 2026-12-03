"""Model backends: Ollama (local), Gemini (hosted), and a fake backend for tests.

Every call returns a dict with the response text plus exact version metadata.
Retries use exponential backoff; Gemini additionally honours server retry
delays and stops cleanly when a daily quota is exhausted.
"""
from __future__ import annotations

import random
import re
import time

import requests


class QuotaExhausted(RuntimeError):
    """Daily quota hit; the runner stops this model and resumes later."""


class FatalModelError(RuntimeError):
    """Not worth retrying (e.g. model not pulled, auth error)."""


# --------------------------------------------------------------------------- Ollama

def ollama_tag(name: str) -> str:
    """Ollama treats a name without a tag as ':latest' ('phi4-mini' == 'phi4-mini:latest')."""
    return name if ":" in name.rsplit("/", 1)[-1] else f"{name}:latest"


class OllamaBackend:
    def __init__(self, name: str, cfg: dict):
        self.name = name
        self.host = cfg["ollama_host"].rstrip("/")
        self.options = {"temperature": cfg["temperature"], "seed": cfg["seed"],
                        "num_predict": cfg["max_tokens"], "num_ctx": cfg["num_ctx"]}
        self.version_info: dict = {}

    def load(self) -> dict:
        try:
            tags = requests.get(f"{self.host}/api/tags", timeout=10).json()
            version = requests.get(f"{self.host}/api/version", timeout=10).json().get("version")
        except requests.RequestException as e:
            raise FatalModelError(f"Ollama not reachable at {self.host}: {e}") from e
        want = ollama_tag(self.name)
        match = [m for m in tags.get("models", [])
                 if ollama_tag(m.get("name", "")) == want or ollama_tag(m.get("model", "")) == want]
        if not match:
            raise FatalModelError(f"model {self.name} is not pulled (run: ollama pull {self.name})")
        m = match[0]
        self.version_info = {"backend": "ollama", "model": self.name, "digest": m.get("digest"),
                             "ollama_version": version, "details": m.get("details", {})}
        return self.version_info

    def generate(self, system: str, user: str) -> dict:
        body = {"model": self.name, "stream": False, "keep_alive": "10m", "options": self.options,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        last = None
        for attempt in range(5):
            try:
                t0 = time.time()
                r = requests.post(f"{self.host}/api/chat", json=body, timeout=600)
                if r.status_code == 404:
                    raise FatalModelError(r.text)
                r.raise_for_status()
                d = r.json()
                return {"text": d["message"]["content"], "latency_s": round(time.time() - t0, 3),
                        "prompt_tokens": d.get("prompt_eval_count"), "output_tokens": d.get("eval_count"),
                        "done_reason": d.get("done_reason"), "model_version": self.version_info.get("digest")}
            except FatalModelError:
                raise
            except requests.RequestException as e:
                last = e
                time.sleep(2 ** attempt)
        raise RuntimeError(f"ollama call failed after retries: {last}")

    def unload(self):
        try:  # keep_alive=0 evicts the model from memory immediately
            requests.post(f"{self.host}/api/generate", json={"model": self.name, "keep_alive": 0}, timeout=60)
        except requests.RequestException:
            pass


# --------------------------------------------------------------------------- Gemini

class GeminiBackend:
    def __init__(self, name: str, cfg: dict, api_key: str):
        from google import genai
        from google.genai import types
        self.name = name
        self.types = types
        # Own retry loop below; a hard timeout stops a 503/overloaded call from hanging.
        self.client = genai.Client(api_key=api_key, http_options=types.HttpOptions(
            timeout=int(cfg.get("gemini_timeout_s", 120)) * 1000,
            retry_options=types.HttpRetryOptions(attempts=1)))
        # "budget0": thinking_budget=0 (2.5/3.1/3.6 Flash); "minimal": thinking_level=minimal
        # (3.5 Flash-Lite rejects thinking_budget); "default": leave the model default.
        self.thinking = cfg.get("thinking", "budget0")
        self.cfg = cfg
        self.min_interval = float(cfg.get("gemini_min_interval_s", 6.5))  # ~9 RPM, under 10 RPM free tier
        self._last_call = 0.0
        self.version_info: dict = {}

    def load(self) -> dict:
        m = self.client.models.get(model=self.name)
        self.version_info = {"backend": "gemini", "model": self.name, "resource": m.name,
                             "version": getattr(m, "version", None), "display_name": m.display_name}
        return self.version_info

    def _config(self, system: str):
        t = self.types
        extra = {}
        if self.thinking == "budget0":
            extra["thinking_config"] = t.ThinkingConfig(thinking_budget=0)
        elif self.thinking == "minimal":
            extra["thinking_config"] = t.ThinkingConfig(thinking_level="minimal")
        return t.GenerateContentConfig(
            system_instruction=system, temperature=self.cfg["temperature"], seed=self.cfg["seed"],
            max_output_tokens=self.cfg["max_tokens"], **extra)

    @staticmethod
    def _retry_delay(err) -> float | None:
        m = re.search(r"retryDelay['\"]?:\s*['\"]?(\d+(?:\.\d+)?)s", str(err))
        return float(m.group(1)) if m else None

    def generate(self, system: str, user: str) -> dict:
        from google.genai import errors
        last = None
        for attempt in range(8):
            wait = self.min_interval - (time.time() - self._last_call)
            if wait > 0:
                time.sleep(wait)
            self._last_call = time.time()
            try:
                t0 = time.time()
                resp = self.client.models.generate_content(model=self.name, contents=user,
                                                           config=self._config(system))
                um = resp.usage_metadata
                cand = resp.candidates[0] if resp.candidates else None
                return {"text": resp.text or "", "latency_s": round(time.time() - t0, 3),
                        "prompt_tokens": getattr(um, "prompt_token_count", None),
                        "output_tokens": getattr(um, "candidates_token_count", None),
                        "thoughts_tokens": getattr(um, "thoughts_token_count", None),
                        "done_reason": str(cand.finish_reason) if cand else None,
                        "model_version": resp.model_version,
                        "thinking_setting": self.thinking,
                        "served_model_mismatch": bool(resp.model_version) and
                        not str(resp.model_version).startswith(self.name)}
            except errors.ClientError as e:
                last = e
                if e.code == 429:
                    if "PerDay" in str(e) or "per day" in str(e).lower():
                        raise QuotaExhausted(f"{self.name}: daily quota exhausted") from e
                    delay = self._retry_delay(e) or min(120, 5 * 2 ** attempt)
                    time.sleep(delay + random.uniform(0, 1))
                    continue
                if e.code in (400, 401, 403, 404):
                    raise FatalModelError(f"{self.name}: HTTP {e.code} {e.status}") from e
                time.sleep(5 * 2 ** attempt)
            except errors.ServerError as e:  # 500/503 overloaded
                last = e
                time.sleep(min(120, 5 * 2 ** attempt))
            except Exception as e:  # network timeout etc.
                last = e
                time.sleep(min(120, 5 * 2 ** attempt))
        raise RuntimeError(f"gemini call failed after retries: {type(last).__name__} {getattr(last, 'code', '')}")

    def unload(self):
        pass


# --------------------------------------------------------------------------- fake (tests)

class FakeBackend:
    """Deterministic stand-in used by tests. Optionally crashes after N calls."""

    def __init__(self, name: str, cfg: dict):
        self.name = name
        self.crash_after = cfg.get("fake_crash_after")
        self.calls = 0

    def load(self) -> dict:
        return {"backend": "fake", "model": self.name}

    def generate(self, system: str, user: str) -> dict:
        self.calls += 1
        if self.crash_after is not None and self.calls > self.crash_after:
            raise KeyboardInterrupt("simulated crash")
        return {"text": f"fake answer #{len(user)}", "latency_s": 0.0, "prompt_tokens": None,
                "output_tokens": None, "done_reason": "stop", "model_version": "fake-1"}

    def unload(self):
        pass


def make_backend(spec: dict, cfg: dict):
    kind = spec["backend"]
    if kind == "ollama":
        return OllamaBackend(spec["name"], cfg)
    if kind == "gemini":
        from .common import get_google_api_key
        key = get_google_api_key()
        if not key:
            raise FatalModelError("GOOGLE_API_KEY not set (env, .env, or Colab secret)")
        return GeminiBackend(spec["name"], cfg, key)
    if kind == "fake":
        return FakeBackend(spec["name"], cfg)
    raise ValueError(f"unknown backend {kind}")
