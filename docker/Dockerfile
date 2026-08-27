# MatrAIx local stack: Playground UI + matraix CLI.
# Survey/Chat run inside this image. Web/OS-app tasks still need host Docker.

# syntax=docker/dockerfile:1

FROM node:20-bookworm-slim AS frontend
WORKDIR /frontend
COPY application/playground/frontend/package.json \
     application/playground/frontend/package-lock.json ./
RUN npm ci
COPY application/playground/frontend ./
RUN npm run build

FROM python:3.12-bookworm AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl git bash \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Optional corporate / self-trusted CAs: put *.crt or *.pem in docker/certs/
COPY docker/certs/ /usr/local/share/ca-certificates/extra/
RUN set -eux; \
    mkdir -p /usr/local/share/ca-certificates/extra; \
    found=0; \
    for f in /usr/local/share/ca-certificates/extra/*.crt /usr/local/share/ca-certificates/extra/*.pem; do \
      [ -f "$f" ] || continue; \
      base="$(basename "$f")"; \
      cp "$f" "/usr/local/share/ca-certificates/${base%.*}.crt"; \
      found=1; \
    done; \
    if [ "$found" = 1 ]; then update-ca-certificates; else update-ca-certificates || true; fi

ENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt \
    UV_SYSTEM_CERTS=true \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:/usr/local/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8765 \
    TOKENIZERS_PARALLELISM=false

WORKDIR /app
COPY . .
COPY --from=frontend /frontend/dist /app/application/playground/frontend/dist

RUN uv venv /opt/venv \
 && uv pip install --python /opt/venv/bin/python -e . \
 && uv pip install --python /opt/venv/bin/python pytest pytest-asyncio httpx \
 && uv pip install --python /opt/venv/bin/python -e packages/playground \
 && uv pip install --python /opt/venv/bin/python -e packages/harbor-langsmith \
 && uv pip install --python /opt/venv/bin/python -e packages/rewardkit \
 && uv pip install --python /opt/venv/bin/python -r application/playground/backend/requirements.txt

COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8765
ENTRYPOINT ["/entrypoint.sh"]
CMD ["playground"]
