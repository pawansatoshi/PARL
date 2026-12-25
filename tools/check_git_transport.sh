#!/usr/bin/env bash
# Read-only Git HTTPS transport check. Do not disable certificate verification.
set -euo pipefail
url="${1:-https://github.com/pawansatoshi/PARL.git}"
case "$url" in
  https://github.com/*) ;;
  *) printf '%s\n' 'Expected a GitHub HTTPS repository URL.' >&2; exit 2 ;;
esac
export GIT_TERMINAL_PROMPT=0
args=()
if [[ -n "${CODEX_PROXY_CERT:-}" ]]; then
  if [[ ! -r "$CODEX_PROXY_CERT" ]]; then
    printf '%s\n' 'Provisioned proxy CA is not readable; aborting.' >&2
    exit 2
  fi
  args+=(-c "http.sslCAInfo=$CODEX_PROXY_CERT")
fi
git "${args[@]}" -c http.sslVerify=true ls-remote "$url" HEAD
