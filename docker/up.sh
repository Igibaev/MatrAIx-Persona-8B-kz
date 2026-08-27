#!/usr/bin/env bash
# One-shot local start: ensure env files exist, then compose up Playground.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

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

echo "[docker/up] building and starting Playground on http://localhost:8765"
exec docker compose up --build "$@"
