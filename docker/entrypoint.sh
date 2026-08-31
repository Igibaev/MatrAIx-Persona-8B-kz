#!/usr/bin/env bash
# Container entrypoint: refresh optional corporate CAs, then run Playground or CLI.
set -euo pipefail

REPO_ROOT="${MATRIX_REPO_ROOT:-/app}"
if [[ ! -f "${REPO_ROOT}/pyproject.toml" ]]; then
  REPO_ROOT="/app"
fi
cd "${REPO_ROOT}"

if [[ -d /app/application/playground/frontend/dist && ! -f "${REPO_ROOT}/application/playground/frontend/dist/index.html" ]]; then
  mkdir -p "${REPO_ROOT}/application/playground/frontend/dist"
  cp -a /app/application/playground/frontend/dist/. "${REPO_ROOT}/application/playground/frontend/dist/" || true
fi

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

install_extra_certs "${REPO_ROOT}/docker/certs"
install_extra_certs /app/docker/certs
install_extra_certs /certs

export SSL_CERT_FILE="${SSL_CERT_FILE:-/etc/ssl/certs/ca-certificates.crt}"
export REQUESTS_CA_BUNDLE="${REQUESTS_CA_BUNDLE:-$SSL_CERT_FILE}"
export UV_SYSTEM_CERTS="${UV_SYSTEM_CERTS:-true}"
export PYTHONPATH="${REPO_ROOT}:${REPO_ROOT}/src:${REPO_ROOT}/environment/runtime:${REPO_ROOT}/environment/agents:${REPO_ROOT}/packages/playground/src:${REPO_ROOT}/application/playground${PYTHONPATH:+:${PYTHONPATH}}"
export MATRIX_HARBOR_COMMAND="${MATRIX_HARBOR_COMMAND:-python -m harbor.cli.main run}"
export TOKENIZERS_PARALLELISM="${TOKENIZERS_PARALLELISM:-false}"
export HOST="${HOST:-0.0.0.0}"
export PORT="${PORT:-8765}"

mkdir -p "${REPO_ROOT}/jobs"

if [[ -f "${REPO_ROOT}/application/playground/.env.local" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "${REPO_ROOT}/application/playground/.env.local"
  set +a
fi

cmd="${1:-playground}"
if [[ $# -gt 0 ]]; then
  shift
fi

case "$cmd" in
  playground)
    cd "${REPO_ROOT}/application/playground"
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
