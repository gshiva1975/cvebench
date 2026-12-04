# CVE score verification benchmark — Mac mini version

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24817402.svg)](https://doi.org/10.5281/zenodo.24817402)

Runs the revised experiment for the paper: baseline, RAG under four retrieval conditions,
the dual gate (value check + source check), the corrective retry, and every results table.
Local models run through **Ollama** on Apple Silicon; GPT-5-mini runs through the OpenAI API.

## Quick start (one script)

```bash
cd cvebench   # this folder
chmod +x deploy.sh run_all.sh
./deploy.sh setup    # tools, models, venv, keys, self-test
./deploy.sh data     # download NVD records
./deploy.sh smoke    # read the raw answers before the long run
./deploy.sh run      # two background terminals: local models + GPT-5-mini
./deploy.sh status   # progress; ./deploy.sh attach to watch, Ctrl-b then d to leave
./deploy.sh tables   # results/tables/summary.md when both have finished
```

The sections below explain each step and can be run by hand instead.

## 1. Setup (once)

```bash
# Python 3.11+ and Ollama
brew install python@3.11 ollama
brew services start ollama          # or open the Ollama app

# The two local models (about 4.4 GB each)
ollama pull mistral:7b-instruct-v0.2-q4_K_M
ollama pull qwen2.5:7b-instruct-q4_K_M

# Project environment
cd cvebench
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Keys
export OPENAI_API_KEY=sk-...        # for GPT-5-mini
export NVD_API_KEY=...              # optional, free at nvd.nist.gov; makes the download ~10x faster
```

A Mac mini with 16 GB of memory is enough: only one 7B model is loaded at a time.

## 2. Check the pipeline offline (1 minute)

```bash
python selftest.py
```

This runs everything with a mock model on made-up records and prints example tables. It
needs no models, keys or internet, and doesn't touch `data/` or `results/`.

## 3. Step 1 — recheck the old Tables 5 and 6 (no model calls)

Export the old per-query records to a CSV with columns `cve_id, model, stage, pred, truth,
entail`, then:

```bash
python recompute_old.py old_results.csv --baseline-stage Baseline --agentic-stage Agentic
```

It prints McNemar counted correctly (abstention = hallucination) next to the old counting,
and the θ sweep judged against the NVD score. Use `--pred-col` etc. if your column names differ.

## 4. Get the data

```bash
python fetch_nvd.py                                  # random 1,000 recent + 200 from 2021
# or reuse the paper's CVE IDs (one per line):
python fetch_nvd.py --ids-file paper_ids.txt --ids-file-2021 paper_ids_2021.txt
```

All CVEs in the date windows in `config.py` are kept as the retrieval index, so the
distractor condition has realistic look-alike records to draw from.

## 5. Step 2 — smoke test (read the raw output before any long run)

```bash
for m in mistral qwen gpt5mini; do
  python run_experiment.py --model $m --stage baseline --limit 20 --smoke
  python run_experiment.py --model $m --stage rag --condition distractor --limit 20 --smoke
done
```

Check that each model gives a number when it has context, and for GPT-5-mini that
`finish` is `stop`, not `length`. If GPT-5-mini still hits `length`, raise
`max_completion_tokens` in `config.py`.

## 6. Full run

```bash
./run_all.sh                      # all three models, all stages and conditions
MODELS="mistral" ./run_all.sh     # one model at a time
```

Every cell resumes if stopped. Each run writes one row per query to `results/raw/`, with
the raw response, parsed score, both gates and the retry.

| Stage | Command | Queries per model |
| --- | --- | --- |
| Baseline, recent | `--stage baseline --targets recent` | 1,000 |
| Baseline, 2021 control | `--stage baseline --targets 2021` | 200 |
| RAG, clean (ID-first) | `--stage rag --condition clean` | 1,000 |
| RAG, semantic-only retrieval | `--stage rag --condition semantic` | 1,000 |
| RAG, distractor context | `--stage rag --condition distractor` | 1,000 |
| Free-text triage note | `--stage rag --condition freetext` | 1,000 |
| Corrective retry | automatic, on gate failures | a few hundred |

**Time.** Roughly 3–5 hours per local model on a recent Mac mini, mostly in the free-text
task, so running overnight works. GPT-5-mini runs over the network; its cost is a few
dollars to low tens of dollars at current pricing (check OpenAI's pricing page).

## 7. Tables

```bash
python analyze.py
```

`results/tables/summary.md` contains the baseline table, the clean-retrieval table with the
oracle row, the stress-condition table with the gate ablation (RAG, Gate 1 only, Gate 2
only, both, both + retry), latency, and McNemar tests (RAG vs gates + retry per condition;
baseline vs final pipeline). All rates come with 95% Wilson intervals. `metrics.csv` and
`mcnemar.csv` hold the same numbers for plotting.

## Corrected scoring (use these numbers)

A post-hoc audit of all 15,600 saved responses found two faults in the score extraction in
`common.py`: dates such as "2024-06" in refusals were read as a score (6.0), and in free-text
notes the 60-character window could cut a score mid-number ("7.2" read as 7) or read list
numbering ("2. The CVSS ...") as a score. `extract_v2.py` fixes both. Exactly 120 readings change.

```bash
python rescore.py   # re-scores results/raw/*.jsonl, no model calls
```

writes `results/tables/metrics_v2.csv` and `mcnemar_v2.csv`, the numbers reported in the paper.
`analyze.py` and `summary.md` keep the original (as-run) scoring for comparison.

`data/emb_recent_*.npy` is not in the repository; it is rebuilt on the first RAG run.
API keys go in `.env`, which is git-ignored.

## What the conditions and gates are

- **clean**: the paper's CVE-ID-first retrieval (the exact record when indexed).
- **semantic**: top-1 cosine only, queried with the CVE ID plus the first 15 words of
  the description, as an analyst holding the advisory text would.
- **distractor**: the target record plus its 3 most similar other records, shuffled.
- **freetext**: the distractor context, but the model writes a 3-sentence triage note; the
  score stated in the note is extracted and checked.
- **Gate 1 (value)**: the reported score equals the score in the record for the queried
  CVE (or the top record if that CVE isn't in the context).
- **Gate 2 (source)**: a record for the queried CVE ID is in the context.
- **Retry**: if either gate fails, fetch the exact record by ID (stands in for the NVD
  API), ask once more with only that record, and gate again; abstain if it fails.

## Differences from the submitted paper — update the Methods section

1. **Quantization**: Q4_K_M GGUF through Ollama instead of bitsandbytes NF4 on an A100. Rerun
   Mistral and Qwen fully on the Mac rather than mixing old and new numbers.
2. **Chat templates**: each model gets its own template (Ollama and the API apply them).
   The old code sent Mistral's `[INST]` format to every model.
3. **GPT-5-mini**: no temperature parameter; `max_completion_tokens` 1,000 (2,000 for free text);
   `reasoning_effort` low. Raw text, finish reason and reasoning tokens are logged.
4. **RAG prompt**: the model may answer UNKNOWN if the queried CVE is not in the records.
5. **Score extraction**: CVE IDs and "CVSS v3.1" labels are removed before the number is read,
   so their digits are never taken as a score.
6. **Gate 2**: CVE-ID source check replaces BART-MNLI entailment, so there is no θ.

## Citation

Cite all versions with DOI [10.5281/zenodo.24817402](https://doi.org/10.5281/zenodo.24817402) (see `CITATION.cff`).
