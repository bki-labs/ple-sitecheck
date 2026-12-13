#!/bin/bash
# Final dev run on a sponsored google-cloud model through kit/model_proxy (Vertex AI, billed to YOUR project).
# NOT for the free route. Run only after the user has created the trial project and said go.
#
# Machine: linux/amd64, Docker, >= 8 CPUs, >= 32 GB RAM, >= 150 GB disk (the 12 world-environment task images are
# about 17 GB each to build; the 2-core / 32 GB Codespace cannot build them). A Compute Engine e2-standard-8 with a
# 200 GB disk inside the same trial project fits; delete it after the run.
#
# Before:  gcloud auth application-default login          (interactive, the project owner does this)
#          export VERTEXAI_PROJECT=<trial project id>     (Vertex AI API enabled; Claude Opus 5.5 enabled in Model Garden
#                                                          for the judge, if the trial account is allowed to use it)
#          export HF_TOKEN=<read token of the account with dataset access>
# Usage:   scripts/final_run.sh RUN_NAME [VARIANT=D] [TASKS=all] [MODEL=gemini-3.8-flash]   (VARIANT: A, C, D, E or T)
#          T = thin: verify feedback only (no triage, checklist call, engineering review, grace turns, placeholders)
#          first a dry run on one task:  scripts/final_run.sh dry D lv-cable-sizing
# Env:     JUDGE_MODEL (default: the kit's, claude-opus-5-5 via the proxy), EXPORT=1 to write artifacts/ into the entry
#          XENV="K=V ..." extra submission env on top of the variant's, e.g. for Claude Opus 5.5:
#            XENV="MAX_OUTPUT_TOKENS=64000 COMPACT_AT_TOKENS=350000 TASK_BUDGET_USD=25"
#          BUDGET_MAX_USD=X  hard dollar stop for the whole run (scripts/opus_budget_guard.py as a callback of the
#            proxy: from $X on every model call is refused); ledger in ~/ple/logs/RUN-V.ledger.jsonl. The proxy must
#            not be running yet. TASK_BUDGET_USD (in XENV) is the per-task stop inside the harness.
set -eu
RUN=$1; V=${2:-D}; TASKS=${3:-all}; MODEL=${4:-gemini-3.8-flash}
: "${VERTEXAI_PROJECT:?set VERTEXAI_PROJECT}" "${HF_TOKEN:?set HF_TOKEN}"
SRC=$(cd "$(dirname "$0")/.." && pwd); KIT=${KIT:-$HOME/ple/kit-src}
CENV=${CENV:-"PROVENANCE_CHECK=1 FINISH_GATE=1 IO_HELPERS=1"}
DENV=${DENV:-"$CENV IO_WRITERS=1 DXF_LAYER_CHECK=1 VALUE_CHECK=1 READBACK=1"}
EENV=${EENV:-"ARCHIVE_SALVAGE=1 STALL_NUDGE=1 TURN_EXTEND_ROUNDS=2 TURN_EXTEND_TURNS=40"}
TENV=${TENV:-"TRIAGE=0 CHECKLIST_LLM=0 ENG_REVIEW=0 MAX_REPAIRS=1 MAX_CONTINUES=2 GRACE_TURNS=0 PLACEHOLDER_DELIVERABLES=0 FIRST_DRAFT_TURN=100000"}
export PATH=$HOME/.local/bin:$PATH
H=$HOME/ple/h-$RUN-$V; rm -rf "$H"; cp -r "$SRC" "$H"; rm -rf "$H/.git" "$H/.venv" "$H/tests/_work"
[ "${EXPORT:-0}" = 1 ] && H=$SRC   # the submission run exports artifacts/ into the real entry
sed -i "s#^model_api: .*#model_api: google-cloud/${MODEL}#" "$H/submission.yaml"
V=$V CENV="$CENV" DENV="$DENV" EENV="$EENV" TENV="$TENV" XENV="${XENV:-}" python3 - "$H/submission.yaml" <<'PY'
import os, re, sys
p = sys.argv[1]; s = open(p).read()
pairs = {"C": os.environ["CENV"], "D": os.environ["DENV"], "E": os.environ["EENV"], "T": os.environ["TENV"]}.get(os.environ["V"], "").split()
pairs += os.environ["XENV"].split()
for kv in pairs:
    k, v = kv.split("=", 1); line = f'  {k}: "{v}"'
    s = re.sub(rf"(?m)^  {re.escape(k)}: .*$", line, s) if re.search(rf"(?m)^  {re.escape(k)}: ", s) else re.sub(r"(?m)^env:\s*$", "env:\n" + line, s, count=1)
open(p, "w").write(s)
PY
[ -s $HOME/ple/model_proxy.key ] || (umask 077; openssl rand -hex 24 > $HOME/ple/model_proxy.key)
export MODEL_PROXY_KEY=$(cat $HOME/ple/model_proxy.key) MODEL_PROXY_URL=http://localhost:4000
cd "$KIT"
PROXY=kit/model_proxy
if [ -n "${BUDGET_MAX_USD:-}" ]; then
  # the guard is a callback inside the proxy: a proxy that is already up was started without it
  if curl -s -m 5 -o /dev/null "$MODEL_PROXY_URL/health/liveliness"; then
    echo "BUDGET_MAX_USD is set but a model proxy is already running on $MODEL_PROXY_URL: stop it first" >&2; exit 1
  fi
  PROXY=$HOME/ple/proxy-guard; rm -rf "$PROXY"; cp -r kit/model_proxy "$PROXY"; cp "$SRC/scripts/opus_budget_guard.py" "$PROXY/"
  sed -i 's/^\( *callbacks: \[\)/\1opus_budget_guard.instance, /' "$PROXY/config.yaml"
  grep -q "opus_budget_guard.instance" "$PROXY/config.yaml" || { echo "could not add the budget guard to $PROXY/config.yaml" >&2; exit 1; }
  export BUDGET_MAX_USD BUDGET_LEDGER=${BUDGET_LEDGER:-$HOME/ple/logs/$RUN-$V.ledger.jsonl}
  echo "budget guard: stop at \$$BUDGET_MAX_USD, ledger $BUDGET_LEDGER"
fi
if ! curl -s -m 5 -o /dev/null "$MODEL_PROXY_URL/health/liveliness"; then
  setsid nohup "$PROXY/start.sh" > $HOME/ple/logs/model_proxy.log 2>&1 < /dev/null &
  for i in $(seq 60); do curl -s -m 5 -o /dev/null "$MODEL_PROXY_URL/health/liveliness" && break; sleep 5; done
fi
uv run python -m kit check "$H" --env-file <(printf 'MODEL_PROXY_URL=%s\nMODEL_PROXY_KEY=%s\n' "$MODEL_PROXY_URL" "$MODEL_PROXY_KEY") 2>&1 | tail -15
ARGS=(--out "runs/$RUN-$V"); [ "$TASKS" = all ] || ARGS+=(--tasks "$TASKS"); [ "${EXPORT:-0}" = 1 ] || ARGS+=(--no-export)
uv run python eval/run.py "$H" --env-file <(printf 'MODEL_PROXY_URL=%s\nMODEL_PROXY_KEY=%s\nHF_TOKEN=%s\n%s' "$MODEL_PROXY_URL" "$MODEL_PROXY_KEY" "$HF_TOKEN" "${JUDGE_MODEL:+JUDGE_MODEL=$JUDGE_MODEL
}") "${ARGS[@]}" 2>&1 | sed -E 's/(hf_)[A-Za-z0-9_-]+/\1***/g' | tee "$HOME/ple/logs/$RUN-$V.log" | tail -40
