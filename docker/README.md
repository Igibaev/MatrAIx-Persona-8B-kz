# Run MatrAIx with Docker

Clone the repo, start Docker Desktop, then:

```bash
git clone <this-repo> && cd MatrAIx-Persona-8B-kz
git checkout testing
bash docker/up.sh
```

Open **http://localhost:8765**. First build takes several minutes. `docker/up.sh` prefers building the SPA **on the Mac** (Node/npm + Keychain) and only copies `dist` into Docker — this avoids `npm ci` `ECONNRESET` inside the Linux image. Later starts reuse the image.

## Morning checklist

1. Docker Desktop is running (`docker info` works).
2. Optional API keys in `.env` and/or `application/playground/.env.local` (copy from the `.example` files if missing). Smoke does not need a key. For **official DeepSeek V4 Flash** set `DEEPSEEK_API_KEY` (from [platform.deepseek.com](https://platform.deepseek.com)) and `MATRIX_PERSONA_MODEL=deepseek/deepseek-v4-flash`.
3. `bash docker/up.sh` → Playground at http://localhost:8765
4. Optional smoke (no API key):

   ```bash
   docker compose --profile smoke run --rm smoke
   ```

Stop with `Ctrl-C` or `docker compose down`.

## Corporate TLS / self-trusted CA

If `docker compose build` fails with `UnknownIssuer` on `pypi.org`, put your CA in `docker/certs/`:

```text
docker/certs/corp-ca.pem    # or .crt
```

Rebuild:

```bash
docker compose build --no-cache
bash docker/up.sh
```

The same files are mounted at runtime so LLM HTTPS also trusts them after a restart.

## `npm ci` / `ECONNRESET` inside Docker

Corporate proxies often reset registry.npmjs.org from Linux build containers. In order of preference:

1. Install Node 20+ on the Mac, then just run `bash docker/up.sh` (host `npm ci` by default).
2. Put the proxy CA in `docker/certs/` so Node inside Docker trusts TLS inspection.
3. If you use an HTTP proxy:

   ```bash
   export HTTPS_PROXY=http://proxy.company.com:8080
   export HTTP_PROXY="$HTTPS_PROXY"
   bash docker/up.sh
   ```

4. Force Docker-side npm (retries + single socket are already on):

   ```bash
   USE_PREBUILT_FRONTEND=0 bash docker/up.sh
   ```

## CLI inside the image

```bash
docker compose run --rm playground smoke
docker compose run --rm playground matraix --help
docker compose run --rm playground bash
```

Survey **auto** jobs run in this container once a key is set. Chat/Web/OS need
**Docker Desktop** as well: Chat starts a sidecar container; Web/OS start Harbor
task containers. After this pull, sidecars join the `matraix_playground`
network so Playground can reach `http://meal-plan-api:8000` (a `127.0.0.1`
port on the Mac is a different localhost from inside the UI container).

### Web / OS-app (`harbor run exited with code 1` / `fetch failed`)

`example-web-browser-use_laptop-choice` **must** start a Playwright container on the **host** Docker daemon. Compose now mounts `/var/run/docker.sock` and the repo at the same host path.

1. Docker Desktop is running (`docker info` on the Mac).
2. `git pull` this branch and `bash docker/up.sh` (rebuilds the image so it has the `docker` CLI).
3. Preflight chip: **Docker** should be green before you click Run on a Web task.
4. First Web run downloads `mcr.microsoft.com/playwright/...` (large). A corporate proxy can still show `fetch failed` on that pull — put the CA in `docker/certs/` and retry, or run a **Survey** task instead.

`fetch failed` in the browser usually means the Playground API dropped the HTTP request (Harbor/Docker crash or lost backend), not a bug in the laptop-choice form.

## DeepSeek V4 Flash

Use the **official DeepSeek API**, not Alibaba DashScope.

```bash
# .env
DEEPSEEK_API_KEY=sk-...
MATRIX_PERSONA_MODEL=deepseek/deepseek-v4-flash
```

Get the key at [platform.deepseek.com](https://platform.deepseek.com). The client talks to `https://api.deepseek.com`. Then `bash docker/up.sh` and pick **DeepSeek V4 Flash** (provider DeepSeek) in Playground.

`DASHSCOPE_API_BASE=https://dashscope-intl.aliyuncs.com/compatible-mode/v1` is **Alibaba Model Studio** (Singapore). That is a different company, a different key, and a different host. A DashScope key will 401 against `api.deepseek.com`, and a DeepSeek key will 401 against DashScope.

`bash docker/up.sh` rewrites an old `.env` that still has
`MATRIX_PERSONA_MODEL=dashscope/deepseek-v4-flash` onto official DeepSeek. A key
already sitting in `DASHSCOPE_API_KEY` is copied to `DEEPSEEK_API_KEY`. Do not
wrap the key in quotes.

## What this stack is

| Included | Not included |
|----------|----------------|
| Playground UI + API on `:8765` | Nested Web/OS Harbor images |
| `matraix smoke` / CLI | Persona 1M dataset (download separately) |
| Dev persona sample in the image | Live bind-mount of source (code is baked in) |
