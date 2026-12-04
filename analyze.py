"""Build every results table from results/raw/*.jsonl (one script = no inconsistencies).

  python analyze.py

Writes results/tables/metrics.csv, mcnemar.csv and summary.md.
Rates are percentages with 95% Wilson intervals. "Hallucination" (H) = fabricated or
abstained, the paper's definition; fabrication and abstention are also reported apart.
"""
import glob

import pandas as pd

from common import RAW, TABLES, load_jsonl, mcnemar_exact, outcome, wilson

VARIANTS = ["RAG (no gates)", "Gate 1 only", "Gate 2 only", "Gates 1+2", "Gates + retry"]


def final_score(r, variant):
    if variant == "RAG (no gates)":
        return r["s_hat"]
    if variant == "Gate 1 only":
        return r["s_hat"] if r["g1"] else None
    if variant == "Gate 2 only":
        return r["s_hat"] if r["g2"] else None
    if variant == "Gates 1+2":
        return r["s_hat"] if r["g1"] and r["g2"] else None
    if variant == "Gates + retry":
        if r["g1"] and r["g2"]:
            return r["s_hat"]
        if r.get("retry") and r["retry_g1"] and r["retry_g2"]:
            return r["retry_s_hat"]
        return None
    raise ValueError(variant)


def expand(rows):
    """One record per (query, variant) with its outcome."""
    out = []
    for r in rows:
        base = {k: r[k] for k in ("model", "stage", "condition", "targets", "cve_id")}
        if r["stage"] != "rag":
            out.append({**base, "variant": "No context", "outcome": r["outcome"],
                        "latency_ms": r["latency_ms"], "extra_calls": 0})
            continue
        for v in VARIANTS:
            retry_used = v == "Gates + retry" and r.get("retry")
            out.append({**base, "variant": v,
                        "outcome": outcome(final_score(r, v), r["s_star"]),
                        "latency_ms": r["latency_ms"] + (r["retry_latency_ms"] if retry_used else 0),
                        "extra_calls": 1 if retry_used else 0})
    return pd.DataFrame(out)


def rate(series, label):
    n, k = len(series), int((series == label).sum())
    lo, hi = wilson(k, n)
    return 100 * k / n, 100 * lo, 100 * hi


def metrics(df):
    rows = []
    for key, g in df.groupby(["model", "stage", "condition", "targets", "variant"], sort=False):
        acc, acc_lo, acc_hi = rate(g["outcome"], "correct")
        fab, fab_lo, fab_hi = rate(g["outcome"], "fabricated")
        abst, abst_lo, abst_hi = rate(g["outcome"], "abstained")
        rows.append(dict(zip(["model", "stage", "condition", "targets", "variant"], key),
                         n=len(g), accuracy=acc, acc_lo=acc_lo, acc_hi=acc_hi,
                         fabrication=fab, fab_lo=fab_lo, fab_hi=fab_hi,
                         abstention=abst, abst_lo=abst_lo, abst_hi=abst_hi,
                         H=fab + abst, coverage=100 - abst,
                         latency_mean_ms=g["latency_ms"].mean(),
                         latency_p95_ms=g["latency_ms"].quantile(0.95),
                         extra_calls_per_query=g["extra_calls"].mean()))
    return pd.DataFrame(rows)


def paired(df, a_sel, b_sel, flag):
    """McNemar on a per-query flag. b = A has flag, B does not; c = the reverse."""
    a = df.query(a_sel).set_index("cve_id")["outcome"]
    b = df.query(b_sel).set_index("cve_id")["outcome"]
    ids = a.index.intersection(b.index)
    fa, fb = flag(a[ids]), flag(b[ids])
    bb, cc = int((fa & ~fb).sum()), int((~fa & fb).sum())
    return len(ids), bb, cc, mcnemar_exact(bb, cc)


def mcnemar_table(df):
    fab = lambda s: s == "fabricated"
    hall = lambda s: s != "correct"
    rows = []
    for (model, cond), _ in df[df.stage == "rag"].groupby(["model", "condition"]):
        rag = f"model=='{model}' and stage=='rag' and condition=='{cond}'"
        for test, flag in (("fabrication", fab), ("hallucination H", hall)):
            n, b, c, p = paired(df, f"{rag} and variant=='RAG (no gates)'",
                                f"{rag} and variant=='Gates + retry'", flag)
            rows.append(dict(model=model, comparison=f"RAG vs Gates + retry ({cond})",
                             flag=test, n=n, b=b, c=c, p=p))
    for model in df.model.unique():
        base = f"model=='{model}' and stage=='baseline' and targets=='recent'"
        final = f"model=='{model}' and stage=='rag' and condition=='clean' and variant=='Gates + retry'"
        if len(df.query(base)) and len(df.query(final)):
            n, b, c, p = paired(df, base, final, hall)
            rows.append(dict(model=model, comparison="Baseline vs final pipeline (clean)",
                             flag="hallucination H", n=n, b=b, c=c, p=p))
    return pd.DataFrame(rows)


def fmt_ci(r, col, lo, hi):
    return f"{r[col]:.1f} [{r[lo]:.1f}, {r[hi]:.1f}]"


def md_table(m, cols_extra=()):
    head = ["Model", "Stage / condition", "Variant", "n", "Accuracy %", "Fabrication %",
            "Abstention %", *[c[0] for c in cols_extra]]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for _, r in m.iterrows():
        sc = r["stage"] if r["stage"] != "rag" else f"rag / {r['condition']}"
        if r["targets"] != "recent":
            sc += f" ({r['targets']})"
        cells = [r["model"], sc, r["variant"], str(r["n"]),
                 fmt_ci(r, "accuracy", "acc_lo", "acc_hi"),
                 fmt_ci(r, "fabrication", "fab_lo", "fab_hi"),
                 fmt_ci(r, "abstention", "abst_lo", "abst_hi"),
                 *[f(r) for _, f in cols_extra]]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    rows = [r for p in sorted(glob.glob(str(RAW / "*.jsonl"))) for r in load_jsonl(p)]
    if not rows:
        print("No results in results/raw yet.")
        return
    df = expand(rows)
    m = metrics(df)
    mc = mcnemar_table(df)
    TABLES.mkdir(parents=True, exist_ok=True)
    m.to_csv(TABLES / "metrics.csv", index=False)
    mc.to_csv(TABLES / "mcnemar.csv", index=False)

    base = m[m.stage != "rag"]
    clean = m[(m.stage == "rag") & (m.condition == "clean") &
              m.variant.isin(["RAG (no gates)", "Gates 1+2", "Gates + retry"])]
    stress = m[(m.stage == "rag") & (m.condition != "clean")]
    extra = (("Extra calls / query", lambda r: f"{r['extra_calls_per_query']:.3f}"),)
    lat = m[m.variant.isin(["No context", "RAG (no gates)", "Gates + retry"])]

    doc = ["# Results\n",
           "Rates in %, with 95% Wilson intervals in brackets.\n",
           "## Baseline (no retrieval)\n", md_table(base),
           "\n## Clean retrieval (CVE-ID-first)\n", md_table(clean, extra),
           "\nDeterministic lookup (oracle): 100% accuracy, 0% fabrication, 0% abstention by construction.\n",
           "\n## Stress conditions and gate ablation\n", md_table(stress, extra),
           "\n## Latency\n",
           "| Model | Stage / condition | Variant | Mean ms | p95 ms |\n|---|---|---|---|---|",
           *[f"| {r.model} | {r.stage}/{r.condition}/{r.targets} | {r.variant} | "
             f"{r.latency_mean_ms:.0f} | {r.latency_p95_ms:.0f} |" for r in lat.itertuples()],
           "\n## McNemar exact tests (paired by CVE)\n",
           "b = first pipeline has the flag and the second does not; c = the reverse.\n",
           "| Model | Comparison | Flag | n | b | c | p |\n|---|---|---|---|---|---|---|",
           *[f"| {r.model} | {r.comparison} | {r.flag} | {r.n} | {r.b} | {r.c} | {r.p:.3g} |"
             for r in mc.itertuples()]]
    (TABLES / "summary.md").write_text("\n".join(doc) + "\n")
    print(f"Wrote {TABLES/'summary.md'}, metrics.csv, mcnemar.csv")


if __name__ == "__main__":
    main()
