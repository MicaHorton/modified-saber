#!/usr/bin/env bash
# Run several run_harness.py arms in parallel, one process per arm.
#
# Usage:
#   scripts/run_arms_parallel.sh [MODEL] [SUBSET] [ARM ...]
#   ARM is one of: plain, try, try-soft, try-env, try-diff   (default: plain try try-soft try-env)
#
# Example:
#   scripts/run_arms_parallel.sh haiku tasks/try_subset_378.json try try-soft try-env
#
# Each arm writes to its own results/<model>_claude_code[_suffix] directory, so arms
# never collide. Do not start two copies of the SAME arm: they would duplicate work.
# Logs go to logs/<model>_<arm>.log. Re-running resumes (finished tasks are skipped).
set -euo pipefail

cd "$(dirname "$0")/.."

# Re-exec with the docker group if this session doesn't have it yet.
if ! docker info >/dev/null 2>&1; then
    if [[ -z "${_ARMS_SG:-}" ]] && getent group docker | grep -qw "$(id -un)"; then
        export _ARMS_SG=1
        exec sg docker -c "$(printf '%q ' "$0" "$@")"
    fi
    echo "Docker is not accessible." >&2
    exit 2
fi

MODEL="${1:-haiku}"
SUBSET="${2:-tasks/try_subset_378.json}"
shift $(( $# >= 2 ? 2 : $# ))
ARMS=("$@")
[[ ${#ARMS[@]} -eq 0 ]] && ARMS=(plain try try-soft try-env)

mkdir -p logs
pids=()
for arm in "${ARMS[@]}"; do
    case "$arm" in
        plain)    flag=() ;;
        try)      flag=(--try) ;;
        try-soft) flag=(--try-soft) ;;
        try-env)  flag=(--try-env) ;;
        try-diff) flag=(--try-diff) ;;
        *) echo "Unknown arm: $arm" >&2; exit 1 ;;
    esac
    log="logs/${MODEL}_${arm}.log"
    python3 run_harness.py --harness claude_code --model "$MODEL" \
        --subset "$SUBSET" "${flag[@]}" >"$log" 2>&1 &
    pids+=($!)
    echo "started $arm (pid $!) -> $log"
done

trap 'echo "stopping..."; kill "${pids[@]}" 2>/dev/null' INT TERM

status=0
for i in "${!pids[@]}"; do
    if wait "${pids[$i]}"; then
        echo "${ARMS[$i]}: done"
    else
        echo "${ARMS[$i]}: FAILED (see logs/${MODEL}_${ARMS[$i]}.log)"
        status=1
    fi
done
exit $status
