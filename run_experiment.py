"""Run one (model, stage, condition) cell and save one JSON row per query.

  python run_experiment.py --model mistral --stage baseline --targets recent
  python run_experiment.py --model mistral --stage baseline --targets 2021
  python run_experiment.py --model mistral --stage rag --condition clean
  python run_experiment.py --model mistral --stage rag --condition semantic
  python run_experiment.py --model mistral --stage rag --condition distractor
  python run_experiment.py --model mistral --stage rag --condition freetext
  python run_experiment.py --model qwen ... --limit 20 --smoke   # smoke test: prints raw output

Stages: baseline (T=0.9, as in the paper), baseline_greedy (T=0), rag.
For rag, Gate 1, Gate 2 and the corrective retry are applied per query; everything is
stored, so analyze.py can compute every ablation without new model calls.
Re-running the same command resumes where it stopped.
"""
import argparse

from tqdm import tqdm

from backends import get_model
from common import (DATA, RAW, RESULTS, append_jsonl, baseline_prompt, extract_reported_score,
                    extract_score, freetext_prompt, gates, load_jsonl, outcome, rag_prompt)
from config import BASELINE_SAMPLED, GREEDY, MAX_TOKENS
from retrieval import Index, build_context, get_embedder


def ask(model, prompt, kind, decoding):
    out = model.chat(prompt, decoding["temperature"], decoding["top_p"], MAX_TOKENS[kind], kind)
    s = extract_reported_score(out["text"]) if kind == "freetext" else extract_score(out["text"])
    return out, s


def run(args):
    corpus = {r["cve_id"]: r for r in load_jsonl(DATA / f"corpus_{args.targets}.jsonl")}
    targets = [l.strip() for l in open(DATA / f"targets_{args.targets}.txt") if l.strip()]
    if args.limit:
        targets = targets[: args.limit]

    cond = args.condition if args.stage == "rag" else "none"
    out_dir = RESULTS / "smoke" if args.smoke else RAW
    out_path = out_dir / f"{args.model}__{args.stage}__{cond}__{args.targets}.jsonl"
    done = {r["cve_id"] for r in load_jsonl(out_path)}
    todo = [t for t in targets if t not in done]
    print(f"{out_path.name}: {len(done)} done, {len(todo)} to run")
    if not todo:
        return

    model = get_model(args.model)
    index = None
    if args.stage == "rag":
        index = Index(list(corpus.values()), get_embedder(args.model == "mock" or args.mock_embed),
                      cache_name=f"{args.targets}{'_mock' if args.model == 'mock' or args.mock_embed else ''}")
    kind = "freetext" if cond == "freetext" else ("rag" if args.stage == "rag" else "baseline")
    decoding = BASELINE_SAMPLED if args.stage == "baseline" else GREEDY

    for cve in tqdm(todo, disable=args.smoke):
        s_star = corpus[cve]["score"]
        row = {"model": args.model, "stage": args.stage, "condition": cond,
               "targets": args.targets, "cve_id": cve, "s_star": s_star}

        if args.stage in ("baseline", "baseline_greedy"):
            out, s = ask(model, baseline_prompt(cve), kind, decoding)
            row.update(raw=out["text"], finish_reason=out["finish_reason"],
                       latency_ms=out["latency_ms"], extra=out["extra"], s_hat=s,
                       outcome=outcome(s, s_star))
        else:
            ctx = build_context(index, cve, cond)
            make = freetext_prompt if kind == "freetext" else rag_prompt
            out, s = ask(model, make(cve, ctx), kind, decoding)
            g1, g2, s_ctx = gates(s, cve, ctx)
            row.update(context_ids=[r["cve_id"] for r in ctx], raw=out["text"],
                       finish_reason=out["finish_reason"], latency_ms=out["latency_ms"],
                       extra=out["extra"], s_hat=s, s_ctx=s_ctx, g1=g1, g2=g2,
                       outcome=outcome(s, s_star))
            # Corrective retry: one action when a gate fails, then abstain if it fails again.
            row.update(retry=False, retry_raw=None, retry_s_hat=None, retry_g1=None,
                       retry_g2=None, retry_latency_ms=0.0)
            if not (g1 and g2):
                rec = index.lookup(cve)  # exact-ID tool call (stands in for the NVD API)
                if rec is not None:
                    out2, s2 = ask(model, make(cve, [rec]), kind, decoding)
                    r1, r2, _ = gates(s2, cve, [rec])
                    row.update(retry=True, retry_raw=out2["text"], retry_s_hat=s2,
                               retry_g1=r1, retry_g2=r2, retry_latency_ms=out2["latency_ms"])

        append_jsonl(out_path, row)
        if args.smoke:
            print(f"\n{cve} truth={s_star} parsed={row['s_hat']} finish={row['finish_reason']} "
                  f"extra={row['extra']}\n  RAW: {row['raw']!r}")
            if row.get("retry"):
                print(f"  RETRY: {row['retry_raw']!r} -> {row['retry_s_hat']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=["mistral", "qwen", "gpt5mini", "mock"])
    ap.add_argument("--stage", required=True, choices=["baseline", "baseline_greedy", "rag"])
    ap.add_argument("--condition", default="clean",
                    choices=["clean", "semantic", "distractor", "freetext"])
    ap.add_argument("--targets", default="recent", choices=["recent", "2021"])
    ap.add_argument("--limit", type=int, help="only the first N targets")
    ap.add_argument("--smoke", action="store_true", help="print raw outputs; save to results/smoke")
    ap.add_argument("--mock-embed", action="store_true", help="offline hashing embedder (tests only)")
    a = ap.parse_args()
    if a.stage == "rag" and a.targets != "recent":
        ap.error("RAG stages use the recent sample only")
    run(a)
