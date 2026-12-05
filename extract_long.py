"""Score extraction for long no-retrieval answers (200-token runs), as used in the paper.

A number counts as the stated score only if it has one decimal place and sits in a sentence
that names the score, not in a sentence giving a range, an example or the 0.0-10.0 scale.
Version numbers ("CVSS v3.1", "version 3.1", "v3.0/1.1") and URLs are removed first.
Bare answers ("7.5") are read directly. Three readings were corrected by hand after reading
every disputed answer; they are listed in MANUAL.
"""
import re
import extract_v2 as X

MANUAL = {  # (model, cve_id): score or None
    ("mistral", "CVE-2021-1267"): 7.2,   # score on its own line after "the following base score:"
    ("mistral", "CVE-2023-53443"): None,  # "such as 9.3 or 10.0": no single score
    ("mistral", "CVE-2023-53484"): None,  # "like 9.0 or above": no single score
}

def extract_long(text):
    t = text or ""
    s = t.strip().rstrip(".")
    if re.fullmatch(r"\d{1,2}(\.\d)?", s):
        v = float(s); return v if 0 <= v <= 10 else None
    c = re.sub(r"<?https?://\S+", "URL", t)
    c = X.clean(c)
    c = re.sub(r"(?i)(cvss\s*[:v]?\s*(?:version\s*)?|version\s+|\bv\s*)\d+(\.\d+)?(/\d+(\.\d+)?)?", " CVSS ", c)
    for sen in re.split(r"(?<=[.!?])\s+|\n+", c):
        k = re.search(r"(?i)\bscore\b", sen)
        if not k or re.search(r"(?i)for example|e\.g\.|for instance|such as a|range|ranges|between", sen):
            continue
        for m in re.finditer(r"(?<![\d./])(\d{1,2}\.\d)(?![\d.]*\d)", sen[k.end():]):
            v = float(m.group(1))
            if 0 <= v <= 10:
                return v
    return None

def score(model, cve_id, text):
    key = (model, cve_id)
    return MANUAL[key] if key in MANUAL else extract_long(text)
