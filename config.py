"""Experiment settings. Edit here, not in the scripts."""

# ---- Models -------------------------------------------------------------
# Local models run through Ollama on Apple Silicon (Q4_K_M GGUF quantization).
# bitsandbytes NF4 (used on the A100) does not run on a Mac, so local-model
# results must be regenerated here and the Methods section updated.
MODELS = {
    "mistral": {"backend": "ollama", "name": "mistral:7b-instruct-v0.2-q4_K_M"},
    "qwen": {"backend": "ollama", "name": "qwen2.5:7b-instruct-q4_K_M"},
    # GPT-5-mini: reasoning model. Do NOT send temperature (only the default is
    # accepted) and give enough tokens for hidden reasoning + the answer.
    "gpt5mini": {
        "backend": "openai",
        "name": "gpt-5-mini",
        "reasoning_effort": "low",
        "max_completion_tokens": 1000,
        "max_completion_tokens_freetext": 2000,
    },
    # Mock model for testing the pipeline without any LLM.
    "mock": {"backend": "mock"},
}

OLLAMA_URL = "http://localhost:11434/api/chat"

# ---- Decoding -----------------------------------------------------------
SEED = 42
BASELINE_SAMPLED = {"temperature": 0.9, "top_p": 0.95}  # matches the paper
GREEDY = {"temperature": 0.0, "top_p": 1.0}
import os
# Baseline token limit can be raised per run, e.g. CVEBENCH_BASELINE_TOKENS=200 (default 20, as first run)
MAX_TOKENS = {"baseline": int(os.environ.get("CVEBENCH_BASELINE_TOKENS", 20)),
              "rag": 50, "freetext": 250}  # local models

# ---- Data ---------------------------------------------------------------
# NVD API 2.0 limits each date range to 120 days; fetch_nvd.py splits longer ranges.
RECENT_WINDOW = ("2025-09-01", "2025-12-29")
OLDER_WINDOW = ("2021-01-01", "2021-04-30")
N_TARGETS_RECENT = 1000
N_TARGETS_OLDER = 200

# ---- Retrieval and conditions -------------------------------------------
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
N_DISTRACTORS = 3          # distractor / freetext: target + 3 nearest other records
SEMANTIC_QUERY_WORDS = 15  # semantic: CVE ID + first N words of the description

# ---- Verification -------------------------------------------------------
TOL = 0.01  # |s_hat - s| < TOL counts as a match (delta in the paper)
