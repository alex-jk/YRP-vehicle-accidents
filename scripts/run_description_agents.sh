#!/usr/bin/env bash
# Launch one headless Claude Code agent per worklist shard, in parallel (see plan.md).
# Agents get web search/fetch, read access, and write access ONLY to data/descriptions/out/.
#
#   bash scripts/run_description_agents.sh                 # all shards, 5 at a time
#   SHARDS="01" bash scripts/run_description_agents.sh     # dry run on one shard
#   SHARDS="03 07" FORCE=1 bash scripts/run_description_agents.sh   # redo specific shards
set -u
cd "$(dirname "$0")/.."

WORKLIST=data/descriptions/worklist.csv
OUT=data/descriptions/out
LOGS=data/descriptions/logs
MAX_PARALLEL=${MAX_PARALLEL:-5}
FORCE=${FORCE:-0}

[ -f "$WORKLIST" ] || { echo "Missing $WORKLIST - run: python3 scripts/build_description_worklist.py"; exit 1; }
command -v claude >/dev/null || { echo "claude CLI not found in PATH"; exit 1; }
mkdir -p "$OUT" "$LOGS"

SHARDS=${SHARDS:-$(seq -f "%02g" 1 10)}

run_shard() {
  local s=$1
  echo "[$(date +%T)] shard $s started"
  claude -p "Follow plan.md in this repository for shard $s. Write your output with the Write tool to $OUT/shard_$s.csv (properly quoted CSV)." \
    --allowedTools "WebSearch" "WebFetch" "Read" "Glob" "Grep" "Write($OUT/**)" \
    > "$LOGS/shard_$s.log" 2>&1
  echo "[$(date +%T)] shard $s finished (exit $?)"
}

for s in $SHARDS; do
  if [ -f "$OUT/shard_$s.csv" ] && [ "$FORCE" != "1" ]; then
    echo "shard $s: output exists, skipping (FORCE=1 to redo)"
    continue
  fi
  while [ "$(jobs -rp | wc -l)" -ge "$MAX_PARALLEL" ]; do sleep 5; done
  run_shard "$s" &
done
wait

echo "Done. Check progress with: python3 scripts/merge_descriptions.py --check"
