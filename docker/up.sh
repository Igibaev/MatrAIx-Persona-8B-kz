#!/usr/bin/env bash
# One-shot local start: ensure env files exist, then compose up Playground.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export DOCKER_BUILDKIT=1
export COMPOSE_DOCKER_CLI_BUILD=1

mkdir -p jobs docker/certs

if [[ ! -f .env && -f .env.example ]]; then
  cp .env.example .env
  echo "[docker/up] created .env from .env.example — add API keys for real runs"
fi

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi
if [[ -f application/playground/.env.local ]]; then
  set -a
  # shellcheck disable=SC1091
  source application/playground/.env.local
  set +a
fi

build_frontend_on_host() {
  local dir="$ROOT/application/playground/frontend"
  echo "[docker/up] building Playground SPA on the host (skips npm-in-Docker)"
  (
    cd "$dir"
    npm config set fetch-retries 8 >/dev/null
    npm config set fetch-retry-mintimeout 20000 >/dev/null
    npm config set fetch-retry-maxtimeout 180000 >/dev/null
    npm config set maxsockets 1 >/dev/null
    local i
    for i in 1 2 3 4 5; do
      echo "[docker/up] host npm ci attempt ${i}/5"
      if npm ci --no-audit --no-fund && npm run build; then
        return 0
      fi
      echo "[docker/up] host npm failed, retrying in $((i * 8))s..."
      sleep $((i * 8))
    done
    return 1
  )
}

mode="${USE_PREBUILT_FRONTEND:-auto}"
if [[ "$mode" == "auto" ]]; then
  if command -v npm >/dev/null 2>&1; then
    if build_frontend_on_host; then
      USE_PREBUILT_FRONTEND=1
    else
      echo "[docker/up] host npm failed; Docker will retry npm ci inside the image"
      USE_PREBUILT_FRONTEND=0
    fi
  else
    echo "[docker/up] no host npm; Docker will install the frontend (retries enabled)"
    USE_PREBUILT_FRONTEND=0
  fi
fi
export USE_PREBUILT_FRONTEND
if [[ -z "${LLM_API_KEY:-}" && -n "${DEEPSEEK_API_KEY:-}" ]]; then
  export LLM_API_KEY="$DEEPSEEK_API_KEY"
elif [[ -z "${LLM_API_KEY:-}" && -n "${DASHSCOPE_API_KEY:-}" ]]; then
  export LLM_API_KEY="$DASHSCOPE_API_KEY"
fi
if [[ "${MATRIX_PERSONA_MODEL:-}" == dashscope/deepseek* && -z "${DEEPSEEK_API_KEY:-}" ]]; then
  echo "[docker/up] MATRIX_PERSONA_MODEL=${MATRIX_PERSONA_MODEL} uses Alibaba DashScope."
  echo "            Official DeepSeek is DEEPSEEK_API_KEY + deepseek/deepseek-v4-flash"
fi

if [[ "${USE_PREBUILT_FRONTEND}" == "1" && ! -d application/playground/frontend/dist ]]; then
  echo "[docker/up] USE_PREBUILT_FRONTEND=1 but frontend/dist is missing." >&2
  echo "            Run: (cd application/playground/frontend && npm ci && npm run build)" >&2
  exit 1
fi

echo "[docker/up] USE_PREBUILT_FRONTEND=${USE_PREBUILT_FRONTEND}"
echo "[docker/up] building and starting Playground on http://localhost:8765"
exec docker compose up --build "$@"
