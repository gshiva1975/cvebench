"""Corrected score extraction (v2) for cvebench.

Fixes two bugs found in the original extractor (common.extract_score /
extract_reported_score), applied to the saved raw responses with no new model calls:
  1. Dates such as "2024-06" were read as a score (6.0).
  2. The free-text keyword window was cut at 60 characters, so "7.2" at the edge became "7",
     and list numbering ("2. The CVSS ...") was read as a score.
"""
import re
_CVE = re.compile(r"CVE-\d{4}-\d{4,}", re.I)
_VEC = re.compile(r"CVSS:\d\.\d/[A-Z:/]+", re.I)          # vector strings
_DATE = re.compile(r"\b\d{4}-\d{1,2}(?:-\d{1,2})?\b")      # 2024-06, 2025-11-03
_NUM = re.compile(r"(?<![\w.\-:/])(\d{1,2}(?:\.\d+)?)(?![\d.]*\d)(?!\.\d)")
_KW = [r"base\s+score", r"score", r"cvss", r"rated"]

def clean(t):
    t = _VEC.sub(" ", t or "")
    t = _CVE.sub(" ", t)
    t = _DATE.sub(" ", t)
    t = re.sub(r"(?i)cvss\s*v\s*\d(\.\d)?", "CVSS", t)
    t = re.sub(r"(?i)cvss\s*(3\.0|3\.1|4\.0)(?=\s*(base|score|vector|:))", "CVSS", t)
    return t

def _is_enum(t, m):
    # "2. " at the start of a line or after a sentence end is a list marker, not a score
    return ("." not in m.group(1) and re.match(r"\.\s", t[m.end():m.end() + 2]) is not None
            and re.search(r"(?:^|\n|[.:]\s)\s*$", t[:m.start()]) is not None)

def extract_score(text):
    """Short answer: first number in [0, 10], or None (abstention)."""
    t = clean(text)
    for m in _NUM.finditer(t):
        if _is_enum(t, m):
            continue
        v = float(m.group(1))
        if 0 <= v <= 10:
            return v
    return None

def extract_reported_score(text):
    """Free-text note: first valid number within 60 characters after a score keyword,
    keywords tried in priority order; the number itself is never cut."""
    t = clean(text)
    for kw in _KW:
        for k in re.finditer("(?i)" + kw, t):
            for m in _NUM.finditer(t, k.end()):
                if m.start() - k.end() > 60:
                    break
                if _is_enum(t, m):
                    continue
                v = float(m.group(1))
                if 0 <= v <= 10:
                    return v
    return None
