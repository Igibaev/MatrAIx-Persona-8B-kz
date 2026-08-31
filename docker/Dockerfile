# MatrAIx local stack: Playground UI + matraix CLI.
# Survey/Chat run inside this image. Web/OS-app tasks still need host Docker.
#
# USE_PREBUILT_FRONTEND=1 copies application/playground/frontend/dist (host npm)
# instead of running npm ci inside Docker — use this when npmjs ECONNRESET.

# syntax=docker/dockerfile:1

ARG USE_PREBUILT_FRONTEND=0
ARG HTTP_PROXY
ARG HTTPS_PROXY
ARG NO_PROXY

FROM node:20-bookworm-slim AS frontend-0
ARG HTTP_PROXY
ARG HTTPS_PROXY
ARG NO_PROXY
ENV NPM_CONFIG_FETCH_RETRIES=8 \
    NPM_CONFIG_FETCH_RETRY_MINTIMEOUT=20000 \
    NPM_CONFIG_FETCH_RETRY_MAXTIMEOUT=180000 \
    NPM_CONFIG_FETCH_TIMEOUT=600000 \
    NPM_CONFIG_MAXSOCKETS=1 \
    NODE_OPTIONS=--use-openssl-ca

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY docker/install-extra-cas.sh docker/npm-ci.sh /tmp/
COPY docker/certs/ /tmp/matraix-certs/
RUN chmod +x /tmp/install-extra-cas.sh /tmp/npm-ci.sh \
 && /tmp/install-extra-cas.sh /tmp/matraix-certs
ENV NODE_EXTRA_CA_CERTS=/etc/ssl/certs/ca-certificates.crt \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

WORKDIR /frontend
COPY application/playground/frontend/package.json \
     application/playground/frontend/package-lock.json ./
RUN --mount=type=cache,target=/root/.npm /tmp/npm-ci.sh
COPY application/playground/frontend ./
RUN npm run build

# Host-built SPA (docker/up.sh runs npm on macOS when Node is available).
FROM busybox:1.36 AS frontend-1
COPY application/playground/frontend/dist /frontend/dist

FROM frontend-${USE_PREBUILT_FRONTEND} AS frontend

FROM python:3.12-bookworm AS runtime
ARG HTTP_PROXY
ARG HTTPS_PROXY
ARG NO_PROXY

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl git bash docker.io \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
COPY docker/install-extra-cas.sh /tmp/install-extra-cas.sh

# Optional corporate / self-trusted CAs: put *.crt or *.pem in docker/certs/
COPY docker/certs/ /tmp/matraix-certs/
RUN chmod +x /tmp/install-extra-cas.sh \
 && /tmp/install-extra-cas.sh /tmp/matraix-certs

ENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt \
    UV_SYSTEM_CERTS=true \
    UV_HTTP_TIMEOUT=300 \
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
