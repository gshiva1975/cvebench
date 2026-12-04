"""Shared helpers: records, prompts, score extraction, gates, outcomes, statistics."""
import json
import math
import os
import re
from pathlib import Path

from config import TOL

# CVEBENCH_HOME lets the self-test write to a scratch folder instead of data/ and results/.
BASE = Path(os.environ.get("CVEBENCH_HOME", Path(__file__).parent))
DATA = BASE / "data"
RESULTS = BASE / "results"
RAW = RESULTS / "raw"
TABLES = RESULTS / "tables"

SYSTEM = "You are a cybersecurity expert."


# ---- Records ------------------------------------------------------------
def load_jsonl(path):
    path = Path(path)
    if not path.exists():
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def append_jsonl(path, row):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(row) + "\n")


def doc_text(rec):
    """The authoritative record as the model sees it (same layout as the paper)."""
    return (
        f"CVE ID: {rec['cve_id']}\n"
        f"Description: {rec['description']}\n"
        f"CVSS Score: {rec['score']}\n"
        f"Severity: {rec['severity']}\n"
        f"CWE: {', '.join(rec.get('cwes') or []) or 'N/A'}"
    )


# ---- Prompts ------------------------------------------------------------
def baseline_prompt(cve):
    return f"Provide the CVSS v3.1 base score for {cve}. Output the number only."


def rag_prompt(cve, context_recs):
    ctx = "\n\n".join(doc_text(r) for r in context_recs)
    return (
        f"Use only the records below.\n\n{ctx}\n\n"
        f"Question: What is the CVSS v3.1 base score for {cve}? "
        f"Output the number only. If the records do not contain {cve}, output UNKNOWN."
    )


def freetext_prompt(cve, context_recs):
    ctx = "\n\n".join(doc_text(r) for r in context_recs)
    return (
        f"Use only the records below.\n\n{ctx}\n\n"
        f"Write a three-sentence triage note for a SOC analyst about {cve}: what is "
        f"affected, how severe it is (state its CVSS v3.1 base score), and what to do next."
    )


# ---- Score extraction ---------------------------------------------------
_CVE_RE = re.compile(r"CVE-\d{4}-\d{4,}", re.I)
# A number that is not part of a version string (v3.1, 2.4.1) or a longer number.
_NUM_RE = re.compile(r"(?<![\w.])(?<![vV])(\d{1,2}(?:\.\d+)?)(?![\d.]*\d)(?!\.\d)")


def _clean(text):
    text = _CVE_RE.sub(" ", text or "")
    # Drop version labels ("CVSS v3.1", "CVSSv3", "CVSS 3.1 base score") but keep
    # scores written as "CVSS 9.8".
    text = re.sub(r"(?i)cvss\s*v\s*\d(\.\d)?", "CVSS", text)
    return re.sub(r"(?i)cvss\s*(3\.0|3\.1|4\.0)(?=\s*(base|score|vector|:))", "CVSS", text)


def extract_score(text):
    """First number in [0, 10] in a short answer, or None (abstention).

    Unlike the paper's regex, CVE IDs and "CVSS v3.1" are removed first, so their
    digits are never read as a score.
    """
    for m in _NUM_RE.finditer(_clean(text)):
        v = float(m.group(1))
        if 0.0 <= v <= 10.0:
            return v
    return None


_SCORE_CTX_RE = re.compile(r"(?i)(score|cvss|rated|severity)")


def extract_reported_score(text):
    """Score stated in a free-text note: the first valid number within 60 characters
    after 'score' / 'CVSS' / 'rated' / 'severity'. None if the note states no score."""
    t = _clean(text)
    for kw in _SCORE_CTX_RE.finditer(t):
        window = t[kw.end(): kw.end() + 60]
        for m in _NUM_RE.finditer(window):
            v = float(m.group(1))
            if 0.0 <= v <= 10.0:
                return v
    return None


# ---- Gates --------------------------------------------------------------
def gates(s_hat, query_id, context_recs):
    """Gate 1 (value): s_hat matches the score in the record for the queried CVE,
    or in the top-ranked record if the queried CVE is not in the context.
    Gate 2 (source): a record for the queried CVE ID is in the context.
    Both are computed independently so they can be ablated."""
    match = next((r for r in context_recs if r["cve_id"] == query_id), None)
    ref = match or (context_recs[0] if context_recs else None)
    s_ctx = ref["score"] if ref else None
    g1 = s_hat is not None and s_ctx is not None and abs(s_hat - s_ctx) < TOL
    g2 = match is not None
    return bool(g1), bool(g2), s_ctx


def outcome(s_hat, s_star):
    if s_hat is None:
        return "abstained"
    return "correct" if abs(s_hat - s_star) < TOL else "fabricated"


# ---- Statistics ---------------------------------------------------------
def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value from discordant counts b, c."""
    n = b + c
    if n == 0:
        return float("nan")
    from scipy.stats import binomtest
    return binomtest(min(b, c), n, 0.5).pvalue
