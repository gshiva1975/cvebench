"""Step 1: recheck the submitted paper's Tables 5 and 6 from its existing per-query records.
No model calls.

Expects ONE CSV (export it from the old notebook) with one row per (model, stage, CVE):
  cve_id, model, stage, pred, truth, entail
- stage: the old stage names; pass them with --baseline-stage / --agentic-stage
- pred:  the score the LLM produced before gating (blank = no number)
- truth: the NVD score
- entail: BART-MNLI entailment score (agentic rows; blank where Gate 2 was skipped)
Column names can be changed with the --*-col options.

  python recompute_old.py old_results.csv --baseline-stage Baseline --agentic-stage Agentic
"""
import argparse

import numpy as np
import pandas as pd

from common import mcnemar_exact

TOL = 0.01


def main(a):
    df = pd.read_csv(a.file).rename(columns={a.cve_col: "cve_id", a.model_col: "model",
                                             a.stage_col: "stage", a.pred_col: "pred",
                                             a.truth_col: "truth", a.entail_col: "entail"})
    df["pred"] = pd.to_numeric(df["pred"], errors="coerce")
    df["entail"] = pd.to_numeric(df.get("entail"), errors="coerce")
    df["match"] = (df["pred"] - df["truth"]).abs() < TOL  # NaN pred -> False

    # Gate 1 compared pred with the retrieved record; with ID-first retrieval that equals truth.
    ag = df[df.stage == a.agentic_stage].copy()
    ag["released"] = ag["match"] & (ag["entail"] >= a.theta)

    print("=== Table 6 check: McNemar, Baseline vs Agentic ===")
    for model, g in df.groupby("model"):
        b_ = g[g.stage == a.baseline_stage].set_index("cve_id")
        a_ = ag[ag.model == model].set_index("cve_id")
        ids = b_.index.intersection(a_.index)
        base_h = ~b_.loc[ids, "match"]
        # Paper definition: an abstention IS a hallucination.
        ag_h = ~a_.loc[ids, "released"]
        b, c = int((base_h & ~ag_h).sum()), int((~base_h & ag_h).sum())
        # What the old script appears to have done: count only fabrications for Agentic.
        ag_fab = a_.loc[ids, "released"] & ~a_.loc[ids, "match"]
        b2, c2 = int((base_h & ~ag_fab).sum()), int((~base_h & ag_fab).sum())
        print(f"{model:12s} n={len(ids)}  correct (H): b={b} c={c} p={mcnemar_exact(b, c):.3g}"
              f"   |  old-style (fabrication only): b={b2} c={c2} p={mcnemar_exact(b2, c2):.3g}")

    print("\n=== Table 5 check: theta sweep, outcomes judged against the NVD score ===")
    print("Only rows that passed Gate 1 can be released, so released answers are correct.")
    for model, g in ag.groupby("model"):
        for th in a.thetas:
            rel = g["match"] & (g["entail"] >= th)
            acc = 100 * (rel & g["match"]).mean()
            fab = 100 * (rel & ~g["match"]).mean()
            print(f"{model:12s} theta={th:.2f}  accuracy={acc:5.1f}  fabrication={fab:4.1f}  "
                  f"abstention={100 - acc - fab:5.1f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--baseline-stage", default="Baseline")
    ap.add_argument("--agentic-stage", default="Agentic")
    ap.add_argument("--theta", type=float, default=0.15)
    ap.add_argument("--thetas", type=float, nargs="+", default=[0.05, 0.10, 0.15, 0.20, 0.25, 0.30])
    for c in ("cve", "model", "stage", "pred", "truth", "entail"):
        ap.add_argument(f"--{c}-col", default="cve_id" if c == "cve" else c)
    main(ap.parse_args())
