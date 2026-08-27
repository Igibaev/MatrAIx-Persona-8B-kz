#!/usr/bin/env bash
# Container entrypoint: refresh optional corporate CAs, then run Playground or CLI.
set -euo pipefail

cd /app

install_extra_certs() {
  local src="$1"
  [[ -d "$src" ]] || return 0
  local found=0
  local f base name
  shopt -s nullglob
  for f in "$src"/*.crt "$src"/*.pem; do
    [[ -f "$f" ]] || continue
    base="$(basename "$f")"
    name="${base%.*}.crt"
    cp "$f" "/usr/local/share/ca-certificates/${name}"
    found=1
  done
  shopt -u nullglob
  if [[ "$found" -eq 1 ]]; then
    update-ca-certificates >/dev/null 2>&1 || true
  fi
}

install_extra_certs /app/docker/certs
install_extra_certs /certs

export SSL_CERT_FILE="${SSL_CERT_FILE:-/etc/ssl/certs/ca-certificates.crt}"
export REQUESTS_CA_BUNDLE="${REQUESTS_CA_BUNDLE:-$SSL_CERT_FILE}"
export UV_SYSTEM_CERTS="${UV_SYSTEM_CERTS:-true}"
export PYTHONPATH="/app:/app/src:/app/environment/runtime:/app/environment/agents:/app/packages/playground/src:/app/application/playground${PYTHONPATH:+:${PYTHONPATH}}"
export MATRIX_HARBOR_COMMAND="${MATRIX_HARBOR_COMMAND:-python -m harbor.cli.main run}"
export TOKENIZERS_PARALLELISM="${TOKENIZERS_PARALLELISM:-false}"
export HOST="${HOST:-0.0.0.0}"
export PORT="${PORT:-8765}"

mkdir -p /app/jobs

if [[ -f /app/application/playground/.env.local ]]; then
  set -a
  # shellcheck disable=SC1091
  source /app/application/playground/.env.local
  set +a
fi

cmd="${1:-playground}"
if [[ $# -gt 0 ]]; then
  shift
fi

case "$cmd" in
  playground)
    cd /app/application/playground
    exec python -m uvicorn backend.api.app:app \
      --host "$HOST" \
      --port "$PORT" \
      --workers 1
    ;;
  smoke)
    exec python -m matraix.cli smoke \
      application/tasks/example-survey_product-feedback \
      "$@"
    ;;
  matraix)
    exec python -m matraix.cli "$@"
    ;;
  bash|sh)
    exec "$cmd" "$@"
    ;;
  *)
    exec "$cmd" "$@"
    ;;
esac
