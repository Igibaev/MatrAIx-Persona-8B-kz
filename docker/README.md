# Run MatrAIx with Docker

Clone the repo, start Docker Desktop, then:

```bash
git clone <this-repo> && cd MatrAIx-Persona-8B-kz
git checkout testing
bash docker/up.sh
```

Open **http://localhost:8765**. First build takes several minutes (Node frontend + Python deps). Later starts reuse the image.

## Morning checklist

1. Docker Desktop is running (`docker info` works).
2. Optional API keys in `.env` and/or `application/playground/.env.local` (copy from the `.example` files if missing). Smoke does not need a key.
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

## CLI inside the image

```bash
docker compose run --rm playground smoke
docker compose run --rm playground matraix --help
docker compose run --rm playground bash
```

Survey/Chat **auto** jobs can run in this container once keys are set. Web and OS-app tasks still need Harbor talking to **host** Docker; that is not wired in this compose file.

## What this stack is

| Included | Not included |
|----------|----------------|
| Playground UI + API on `:8765` | Nested Web/OS Harbor images |
| `matraix smoke` / CLI | Persona 1M dataset (download separately) |
| Dev persona sample in the image | Live bind-mount of source (code is baked in) |
