#!/bin/sh
# PreToolUse (HANDOFF-0028). Every tool call passes through the Python guard, which writes the
# intent and blocks by resolved path. The guard's own verdict is exit 0 (proceed) or 2 (block).
# Anything else, including uv or Python failing to start or an import error, is mapped to 2:
# a guard that cannot run fails closed (ADR-013 §2). No `exec`: the mapping must run.
# The environment passes through unchanged: in loop mode `KGME_LOOP_HANDOFF` and `KGME_LOOP_RUN`
# (set by `kgme review --loop`, HANDOFF-0043) make the guard refuse file writes outside the
# handoff's Outputs list (guard rule 5, HANDOFF-0045 §2).
payload=$(cat)
err=$(printf '%s\n' "$payload" \
  | uv run --frozen --project "$CLAUDE_PROJECT_DIR" python -P -m kgme.hooks.pre_tool_guard \
    --project "$CLAUDE_PROJECT_DIR" 2>&1 >/dev/null)
code=$?
if [ "$code" -eq 0 ]; then
  exit 0
fi
if [ "$code" -eq 2 ]; then
  printf '%s\n' "$err" >&2
  exit 2
fi
main=$(git -C "$CLAUDE_PROJECT_DIR" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)
main=${main%/.git}
if [ -n "$main" ] && [ "$main" != "$CLAUDE_PROJECT_DIR" ]; then
  echo "guard: this workspace's package did not import (exit $code);" \
    "the main checkout's guard at $main judges the call" >&2
  printf '%s\n' "$payload" \
    | uv run --frozen --project "$main" python -P -m kgme.hooks.pre_tool_guard \
      --project "$CLAUDE_PROJECT_DIR" --fallback-stderr "$err"
  code=$?
  if [ "$code" -eq 0 ] || [ "$code" -eq 2 ]; then
    exit "$code"
  fi
else
  printf '%s\n' "$err" >&2
fi
echo "refused: guard exited $code before deciding (startup or import failure); failing closed" >&2
exit 2
