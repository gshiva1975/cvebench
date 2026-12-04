"""Model backends: Ollama (local), OpenAI (GPT-5-mini) and a mock for testing.

Every backend returns a dict: text, finish_reason, latency_ms, extra (dict).
Chat templates are applied by Ollama / the API, so each model gets its own format.
"""
import os
import random
import re
import time

import requests

from config import MODELS, OLLAMA_URL, SEED
from common import SYSTEM


class OllamaModel:
    def __init__(self, cfg):
        self.name = cfg["name"]

    def chat(self, prompt, temperature, top_p, max_tokens, kind):
        body = {
            "model": self.name,
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": prompt}],
            "stream": False,
            "options": {"temperature": temperature, "top_p": top_p,
                        "num_predict": max_tokens, "seed": SEED},
        }
        t0 = time.perf_counter()
        r = requests.post(OLLAMA_URL, json=body, timeout=600)
        r.raise_for_status()
        j = r.json()
        return {
            "text": j["message"]["content"],
            "finish_reason": j.get("done_reason"),
            "latency_ms": (time.perf_counter() - t0) * 1000,
            "extra": {"eval_count": j.get("eval_count")},
        }


class OpenAIModel:
    """GPT-5-mini. Temperature is not sent: GPT-5 models only accept the default.
    max_completion_tokens covers hidden reasoning AND the visible answer."""

    def __init__(self, cfg):
        from openai import OpenAI
        self.client = OpenAI()  # reads OPENAI_API_KEY
        self.cfg = cfg

    def chat(self, prompt, temperature, top_p, max_tokens, kind):
        limit = self.cfg["max_completion_tokens_freetext" if kind == "freetext"
                         else "max_completion_tokens"]
        t0 = time.perf_counter()
        for attempt in range(5):
            try:
                resp = self.client.chat.completions.create(
                    model=self.cfg["name"],
                    messages=[{"role": "system", "content": SYSTEM},
                              {"role": "user", "content": prompt}],
                    max_completion_tokens=limit,
                    reasoning_effort=self.cfg["reasoning_effort"],
                )
                break
            except Exception as e:  # rate limits / transient errors: back off, then fail loudly
                if attempt == 4:
                    raise
                print(f"  OpenAI error ({e.__class__.__name__}); retrying in {2 ** attempt * 5}s")
                time.sleep(2 ** attempt * 5)
        ch = resp.choices[0]
        details = getattr(resp.usage, "completion_tokens_details", None)
        return {
            "text": ch.message.content or "",
            "finish_reason": ch.finish_reason,
            "latency_ms": (time.perf_counter() - t0) * 1000,
            "extra": {
                "completion_tokens": resp.usage.completion_tokens,
                "reasoning_tokens": getattr(details, "reasoning_tokens", None),
            },
        }


class MockModel:
    """Pretends to be an LLM so the whole pipeline can be tested offline.
    With context it usually copies the first record's score, sometimes a neighbour's."""

    def __init__(self, cfg):
        self.rng = random.Random(SEED)

    def chat(self, prompt, temperature, top_p, max_tokens, kind):
        scores = [float(s) for s in re.findall(r"CVSS Score: ([\d.]+)", prompt)]
        r = self.rng.random()
        if not scores:
            text = "I don't know." if r < 0.5 else f"{self.rng.choice([5.3, 7.5, 9.8])}"
        else:
            s = scores[0] if (r < 0.85 or len(scores) == 1) else self.rng.choice(scores[1:])
            text = (f"The issue affects the product. It has a CVSS v3.1 base score of {s}. "
                    f"Patch to version 2.4.1 immediately." if kind == "freetext" else f"{s}")
        return {"text": text, "finish_reason": "stop", "latency_ms": 1.0, "extra": {}}


def get_model(key):
    cfg = MODELS[key]
    return {"ollama": OllamaModel, "openai": OpenAIModel, "mock": MockModel}[cfg["backend"]](cfg)
