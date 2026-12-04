#!/usr/bin/env bash
# Full run on the Mac mini. Safe to stop and restart: every cell resumes.
# Usage:  ./run_all.sh                 (all models)
#         MODELS="mistral qwen" ./run_all.sh
set -euo pipefail
cd "$(dirname "$0")"
MODELS="${MODELS:-mistral qwen gpt5mini}"

for m in $MODELS; do
  echo "================ $m ================"
  python run_experiment.py --model "$m" --stage baseline --targets recent
  python run_experiment.py --model "$m" --stage baseline --targets 2021
  for c in clean semantic distractor freetext; do
    python run_experiment.py --model "$m" --stage rag --condition "$c"
  done
done

python analyze.py
echo "Done. See results/tables/summary.md"
