"""Re-score saved cvebench responses with the corrected extractor (extract_v2) and rebuild
metrics_v2.csv and mcnemar_v2.csv. No model calls.

  python rescore.py            # run from the cvebench folder (reads results/raw/*.jsonl)
"""
import glob, json, sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import extract_v2 as X
from common import wilson, mcnemar_exact, RAW, TABLES
TOL = 0.01
VAR = ["RAG (no gates)", "Gate 1 only", "Gate 2 only", "Gates 1+2", "Gates + retry"]

def oc(s, t):
    return "abstained" if s is None or pd.isna(s) else ("correct" if abs(s - t) < TOL else "fabricated")

def main():
    rows = [json.loads(l) for p in sorted(glob.glob(str(RAW / "*.jsonl"))) for l in open(p) if l.strip()]
    recs = []
    for r in rows:
        ft = r["condition"] == "freetext"
        ex = X.extract_reported_score if ft else X.extract_score
        s = ex(r["raw"])
        base = {k: r[k] for k in ("model", "stage", "condition", "targets", "cve_id")}
        if r["stage"] != "rag":
            recs.append({**base, "variant": "No context", "outcome": oc(s, r["s_star"]),
                         "latency_ms": r["latency_ms"], "extra_calls": 0})
            continue
        g1 = s is not None and r["s_ctx"] is not None and abs(s - r["s_ctx"]) < TOL
        g2 = bool(r["g2"])
        s2 = ex(r["retry_raw"]) if r.get("retry") else None
        rg = s2 is not None and abs(s2 - r["s_star"]) < TOL   # retry context = exact record
        for v in VAR:
            fs = {"RAG (no gates)": s, "Gate 1 only": s if g1 else None, "Gate 2 only": s if g2 else None,
                  "Gates 1+2": s if g1 and g2 else None}.get(v)
            used = False
            if v == "Gates + retry":
                fs = s if g1 and g2 else (s2 if r.get("retry") and rg else None)
                used = not (g1 and g2) and bool(r.get("retry"))
            recs.append({**base, "variant": v, "outcome": oc(fs, r["s_star"]),
                         "latency_ms": r["latency_ms"] + (r["retry_latency_ms"] if used else 0),
                         "extra_calls": int(used)})
    D = pd.DataFrame(recs)
    out = []
    for key, g in D.groupby(["model", "stage", "condition", "targets", "variant"], sort=False):
        d = dict(zip(["model", "stage", "condition", "targets", "variant"], key)); n = len(g); d["n"] = n
        for lab, nm in [("correct", "acc"), ("fabricated", "fab"), ("abstained", "abst")]:
            k = int((g.outcome == lab).sum()); lo, hi = wilson(k, n)
            d.update({nm: 100 * k / n, nm + "_lo": 100 * lo, nm + "_hi": 100 * hi, nm + "_k": k})
        d.update(lat_mean=g.latency_ms.mean(), lat_p95=g.latency_ms.quantile(.95), extra=g.extra_calls.mean())
        out.append(d)
    TABLES.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(out).to_csv(TABLES / "metrics_v2.csv", index=False)
    def paired(a, b, flag):
        A = D.query(a).set_index("cve_id").outcome; B = D.query(b).set_index("cve_id").outcome
        ids = A.index.intersection(B.index); fa, fb = flag(A[ids]), flag(B[ids])
        bb, cc = int((fa & ~fb).sum()), int((~fa & fb).sum()); return len(ids), bb, cc, mcnemar_exact(bb, cc)
    mc = []
    for (m, c), _ in D[D.stage == "rag"].groupby(["model", "condition"]):
        q = f"model=='{m}' and stage=='rag' and condition=='{c}'"
        for nm, fl in [("fabrication", lambda s: s == "fabricated"), ("error", lambda s: s != "correct")]:
            n, b, cc, p = paired(q + " and variant=='RAG (no gates)'", q + " and variant=='Gates + retry'", fl)
            mc.append(dict(model=m, comparison=f"RAG vs Gates+retry ({c})", flag=nm, n=n, b=b, c=cc, p=p))
    for m in D.model.unique():
        n, b, cc, p = paired(f"model=='{m}' and stage=='baseline' and targets=='recent'",
                             f"model=='{m}' and stage=='rag' and condition=='clean' and variant=='Gates + retry'",
                             lambda s: s != "correct")
        mc.append(dict(model=m, comparison="Baseline vs final (clean)", flag="error", n=n, b=b, c=cc, p=p))
    pd.DataFrame(mc).to_csv(TABLES / "mcnemar_v2.csv", index=False)
    print("Wrote", TABLES / "metrics_v2.csv", "and", TABLES / "mcnemar_v2.csv")

if __name__ == "__main__":
    main()
