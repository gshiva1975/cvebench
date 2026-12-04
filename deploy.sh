#!/usr/bin/env bash
# One script for the whole experiment on the Mac mini.
#
#   ./deploy.sh setup    install tools, models, venv, keys; run the self-test
#   ./deploy.sh data     download the NVD records (skips if already there)
#   ./deploy.sh smoke    20-query test per model; prints raw answers to read
#   ./deploy.sh run      start the full run in two background terminals (tmux)
#   ./deploy.sh status   show progress
#   ./deploy.sh attach   watch a run live (detach again with Ctrl-b then d)
#   ./deploy.sh tables   build results/tables/summary.md
#   ./deploy.sh stop     stop both runs (restart later with "run"; it resumes)
#
# The runs live in tmux sessions, so they keep going if you close Terminal.
set -euo pipefail
cd "$(dirname "$0")"
DIR="$(pwd)"
VENV="$DIR/.venv"
ENVFILE="$DIR/.env"
LOCAL_SESSION="cve-local"
GPT_SESSION="cve-gpt"
OLLAMA_MODELS=("mistral:7b-instruct-v0.2-q4_K_M" "qwen2.5:7b-instruct-q4_K_M")

say()  { printf "\n\033[1m==> %s\033[0m\n" "$*"; }
fail() { printf "\033[31mERROR: %s\033[0m\n" "$*"; exit 1; }

activate() {
  [ -d "$VENV" ] || fail "No virtual environment yet. Run: ./deploy.sh setup"
  # shellcheck disable=SC1091
  source "$VENV/bin/activate"
  if [ -f "$ENVFILE" ]; then set -a; source "$ENVFILE"; set +a; fi
}

need_ollama() {
  curl -s http://localhost:11434/api/tags >/dev/null 2>&1 && return
  say "Starting Ollama"
  brew services start ollama >/dev/null
  for _ in $(seq 1 20); do
    curl -s http://localhost:11434/api/tags >/dev/null 2>&1 && return
    sleep 1
  done
  fail "Ollama is not responding. Open the Ollama app or run: brew services restart ollama"
}

cmd_setup() {
  say "Checking Homebrew"
  command -v brew >/dev/null || fail "Homebrew is missing. Install it from https://brew.sh, then rerun."

  say "Installing Python 3.11, Ollama and tmux (skips what is already installed)"
  for pkg in python@3.11 ollama tmux; do
    brew list "$pkg" >/dev/null 2>&1 || brew install "$pkg"
  done
  PY="$(brew --prefix python@3.11)/bin/python3.11"

  need_ollama
  say "Downloading the local models (about 4.4 GB each, once)"
  for m in "${OLLAMA_MODELS[@]}"; do ollama pull "$m"; done

  say "Creating the virtual environment in .venv"
  [ -d "$VENV" ] || "$PY" -m venv "$VENV"
  # shellcheck disable=SC1091
  source "$VENV/bin/activate"
  pip install --upgrade pip -q
  pip install -r requirements.txt -q

  if [ ! -f "$ENVFILE" ]; then
    say "API keys (saved to .env, readable only by you; never share or commit this file)"
    read -r -s -p "OpenAI API key (Enter to skip GPT-5-mini): " OPENAI; echo
    read -r -s -p "NVD API key (Enter to skip; download is slower): " NVD; echo
    umask 077
    { [ -n "$OPENAI" ] && echo "OPENAI_API_KEY=$OPENAI"
      [ -n "$NVD" ] && echo "NVD_API_KEY=$NVD"; } > "$ENVFILE" || true
    chmod 600 "$ENVFILE"
  else
    echo ".env already exists; keeping your keys. Delete it to enter new ones."
  fi

  say "Self-test with a mock model"
  python selftest.py | tail -1
  say "Setup done. Next: ./deploy.sh data"
}

cmd_data() {
  activate
  if [ -f data/targets_recent.txt ] && [ -f data/targets_2021.txt ]; then
    echo "Data already downloaded ($(wc -l < data/targets_recent.txt | tr -d ' ') recent targets)."
    return
  fi
  say "Downloading NVD records"
  if [ -f paper_ids.txt ]; then
    extra=(--ids-file paper_ids.txt)
    [ -f paper_ids_2021.txt ] && extra+=(--ids-file-2021 paper_ids_2021.txt)
    python fetch_nvd.py "${extra[@]}"
  else
    python fetch_nvd.py
  fi
  say "Data ready. Next: ./deploy.sh smoke"
}

gpt_enabled() { [ -n "${OPENAI_API_KEY:-}" ]; }

cmd_smoke() {
  activate
  need_ollama
  [ -f data/targets_recent.txt ] || fail "No data yet. Run: ./deploy.sh data"
  models=(mistral qwen)
  gpt_enabled && models+=(gpt5mini) || echo "No OpenAI key in .env: skipping GPT-5-mini."
  for m in "${models[@]}"; do
    say "Smoke test: $m (read the RAW lines: is there a number? finish=stop?)"
    python run_experiment.py --model "$m" --stage rag --condition distractor --limit 20 --smoke
  done
  say "If the answers look right: ./deploy.sh run"
}

cmd_run() {
  activate
  need_ollama
  [ -f data/targets_recent.txt ] || fail "No data yet. Run: ./deploy.sh data"
  start() {  # session name, models
    if tmux has-session -t "$1" 2>/dev/null; then
      echo "$1 is already running."
      return
    fi
    tmux new-session -d -s "$1" -c "$DIR" \
      "source '$VENV/bin/activate'; set -a; [ -f '$ENVFILE' ] && source '$ENVFILE'; set +a; \
       caffeinate -i env MODELS='$2' ./run_all.sh 2>&1 | tee -a 'results/$1.log'; \
       echo; echo 'Finished. Press Enter to close.'; read"
    echo "Started $1 ($2)."
  }
  mkdir -p results
  start "$LOCAL_SESSION" "mistral qwen"
  if gpt_enabled; then start "$GPT_SESSION" "gpt5mini"
  else echo "No OpenAI key in .env: GPT-5-mini not started."; fi
  say "Running in the background. Check with ./deploy.sh status; watch with ./deploy.sh attach"
}

cmd_status() {
  activate
  [ -f data/targets_recent.txt ] || fail "No data yet. Run: ./deploy.sh data"
  total=$(wc -l < data/targets_recent.txt | tr -d ' ')
  older=$(wc -l < data/targets_2021.txt | tr -d ' ')
  say "Progress (queries done / target)"
  for f in results/raw/*.jsonl; do
    [ -e "$f" ] || { echo "Nothing written yet."; break; }
    want=$total; [[ "$f" == *__2021.jsonl ]] && want=$older
    printf "  %-55s %5s / %s\n" "$(basename "$f" .jsonl)" "$(wc -l < "$f" | tr -d ' ')" "$want"
  done
  say "Sessions"
  for s in "$LOCAL_SESSION" "$GPT_SESSION"; do
    tmux has-session -t "$s" 2>/dev/null && echo "  $s: running" || echo "  $s: not running"
  done
}

cmd_attach() {
  s="${1:-$LOCAL_SESSION}"
  echo "Attaching to $s. Detach (leave it running) with Ctrl-b, then d."
  tmux attach -t "$s"
}

cmd_tables() {
  activate
  python analyze.py
  open results/tables/summary.md 2>/dev/null || true
}

cmd_stop() {
  for s in "$LOCAL_SESSION" "$GPT_SESSION"; do
    tmux kill-session -t "$s" 2>/dev/null && echo "Stopped $s." || true
  done
  echo "Restart any time with ./deploy.sh run; finished queries are kept."
}

case "${1:-}" in
  setup) cmd_setup ;;
  data) cmd_data ;;
  smoke) cmd_smoke ;;
  run) cmd_run ;;
  status) cmd_status ;;
  attach) cmd_attach "${2:-}" ;;
  tables) cmd_tables ;;
  stop) cmd_stop ;;
  *) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//' ;;
esac
