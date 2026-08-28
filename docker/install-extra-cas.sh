#!/usr/bin/env bash
# Install optional extra CAs from a directory of *.crt / *.pem files.
set -euo pipefail

src="${1:-/tmp/matraix-certs}"
mkdir -p /usr/local/share/ca-certificates
found=0
shopt -s nullglob
for f in "$src"/*.crt "$src"/*.pem; do
  [[ -f "$f" ]] || continue
  base="$(basename "$f")"
  cp "$f" "/usr/local/share/ca-certificates/${base%.*}.crt"
  found=1
done
if [[ "$found" -eq 1 ]]; then
  update-ca-certificates
fi
