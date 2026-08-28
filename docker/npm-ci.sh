#!/usr/bin/env bash
# npm ci with long timeouts, one socket, and retries (corporate proxies reset).
set -euo pipefail

if [[ -z "${HTTP_PROXY:-}" ]]; then unset HTTP_PROXY http_proxy || true; fi
if [[ -z "${HTTPS_PROXY:-}" ]]; then unset HTTPS_PROXY https_proxy || true; fi
if [[ -n "${HTTP_PROXY:-}${HTTPS_PROXY:-}" ]]; then
  npm config set proxy "${HTTP_PROXY:-$HTTPS_PROXY}"
  npm config set https-proxy "${HTTPS_PROXY:-$HTTP_PROXY}"
fi
npm config set fetch-retries 8
npm config set fetch-retry-mintimeout 20000
npm config set fetch-retry-maxtimeout 180000
npm config set fetch-timeout 600000
npm config set maxsockets 1
npm config set audit false
npm config set fund false
npm config set update-notifier false

attempts="${NPM_CI_ATTEMPTS:-6}"
for i in $(seq 1 "$attempts"); do
  echo "[npm-ci] attempt ${i}/${attempts}"
  if npm ci --no-audit --no-fund; then
    exit 0
  fi
  echo "[npm-ci] failed (ECONNRESET / proxy). Retrying in $((i * 12))s..."
  sleep $((i * 12))
done

echo "[npm-ci] giving up after ${attempts} attempts." >&2
echo "Hint: build the SPA on the host (macOS Keychain) then:" >&2
echo "  USE_PREBUILT_FRONTEND=1 bash docker/up.sh" >&2
exit 1
