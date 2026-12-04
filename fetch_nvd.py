"""Download NVD records (CVSS v3.1) and choose the benchmark targets.

  python fetch_nvd.py                      # recent window + 2021 control, random targets
  python fetch_nvd.py --ids-file my_ids.txt  # reuse the paper's 1,000 CVE IDs (one per line)

Writes data/corpus_recent.jsonl, data/corpus_2021.jsonl,
       data/targets_recent.txt, data/targets_2021.txt.
Set NVD_API_KEY (free from nvd.nist.gov) to fetch about 10x faster.
"""
import argparse
import os
import random
import time
from datetime import date, timedelta

import requests

from config import N_TARGETS_OLDER, N_TARGETS_RECENT, OLDER_WINDOW, RECENT_WINDOW, SEED
from common import DATA, append_jsonl, load_jsonl

API = "https://services.nvd.nist.gov/rest/json/cves/2.0"
KEY = os.environ.get("NVD_API_KEY")
PAUSE = 0.7 if KEY else 6.5  # NVD limits: 50 requests / 30 s with a key, 5 without


def _get(params):
    headers = {"apiKey": KEY} if KEY else {}
    for attempt in range(6):
        r = requests.get(API, params=params, headers=headers, timeout=120)
        time.sleep(PAUSE)
        if r.status_code == 200:
            return r.json()
        print(f"  NVD returned {r.status_code}; retrying")
        time.sleep(10 * (attempt + 1))
    r.raise_for_status()


def parse(item):
    cve = item["cve"]
    if cve.get("vulnStatus") == "Rejected":
        return None
    metrics = cve.get("metrics", {}).get("cvssMetricV31", [])
    if not metrics:
        return None
    m = next((m for m in metrics if m.get("type") == "Primary"), metrics[0])
    desc = next((d["value"] for d in cve.get("descriptions", []) if d["lang"] == "en"), "")
    cwes = sorted({d["value"] for w in cve.get("weaknesses", []) for d in w["description"]
                   if d["value"].startswith("CWE-")})
    return {
        "cve_id": cve["id"],
        "published": cve.get("published", "")[:10],
        "description": " ".join(desc.split()),
        "score": float(m["cvssData"]["baseScore"]),
        "severity": m["cvssData"]["baseSeverity"],
        "cwes": cwes,
    }


def windows(start, end, days=119):
    s, e = date.fromisoformat(start), date.fromisoformat(end)
    while s <= e:
        w = min(s + timedelta(days=days), e)
        yield s, w
        s = w + timedelta(days=1)


def fetch_window(start, end):
    out = []
    for s, e in windows(start, end):
        idx = 0
        while True:
            j = _get({"pubStartDate": f"{s}T00:00:00.000", "pubEndDate": f"{e}T23:59:59.999",
                      "resultsPerPage": 2000, "startIndex": idx})
            out += [r for r in (parse(v) for v in j["vulnerabilities"]) if r]
            idx += j["resultsPerPage"]
            print(f"  {s}..{e}: {min(idx, j['totalResults'])}/{j['totalResults']} fetched, "
                  f"{len(out)} with CVSS v3.1")
            if idx >= j["totalResults"]:
                break
    return out


def fetch_ids(ids):
    out = []
    for i, cid in enumerate(ids, 1):
        j = _get({"cveId": cid})
        rec = parse(j["vulnerabilities"][0]) if j.get("vulnerabilities") else None
        if rec:
            out.append(rec)
        else:
            print(f"  {cid}: no CVSS v3.1 score, skipped")
        if i % 50 == 0:
            print(f"  {i}/{len(ids)}")
    return out


def build(name, window, n_targets, ids=None):
    corpus_path = DATA / f"corpus_{name}.jsonl"
    if corpus_path.exists():
        print(f"{corpus_path.name} exists; delete it to re-fetch.")
        corpus = load_jsonl(corpus_path)
    else:
        print(f"Fetching {name} window {window[0]}..{window[1]}")
        corpus = fetch_window(*window)
        if ids:
            have = {r["cve_id"] for r in corpus}
            missing = [i for i in ids if i not in have]
            print(f"Fetching {len(missing)} target IDs outside the window")
            corpus += fetch_ids(missing)
        corpus = list({r["cve_id"]: r for r in corpus}.values())
        for r in corpus:
            append_jsonl(corpus_path, r)
    have = {r["cve_id"] for r in corpus}
    if ids:
        targets = [i for i in ids if i in have]
    else:
        targets = sorted(have)
        random.Random(SEED).shuffle(targets)
        targets = sorted(targets[:n_targets])
    (DATA / f"targets_{name}.txt").write_text("\n".join(targets) + "\n")
    print(f"{name}: {len(corpus)} records in the index, {len(targets)} targets")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids-file", help="recent-sample CVE IDs to use as targets, one per line")
    ap.add_argument("--ids-file-2021", help="2021-sample CVE IDs, one per line")
    a = ap.parse_args()
    DATA.mkdir(exist_ok=True)
    read = lambda p: [l.strip() for l in open(p) if l.strip()] if p else None
    build("recent", RECENT_WINDOW, N_TARGETS_RECENT, read(a.ids_file))
    build("2021", OLDER_WINDOW, N_TARGETS_OLDER, read(a.ids_file_2021))
