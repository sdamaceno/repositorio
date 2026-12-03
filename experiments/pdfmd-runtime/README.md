# PDFMD Granite V2 500M - experimental verified OCI runtime

This branch contains only code and synthetic input generation; no institutional PDFs or private files.

CI workflow: https://github.com/sdamaceno/repositorio/actions/workflows/pdfmd-build-real-container.yml

The workflow validates genuine Granite inference at image-build time, then runs an authenticated loopback-only HTTP conversion of an original synthetic PDF, and publishes to GHCR only on success. Verify the workflow conclusion and container digest before using the image.

Image candidate: `ghcr.io/sdamaceno/pdfmd-granite-v2-500m:0.11-proof` (not proof of publication until CI push succeeds).

## Run on an authorized Linux server

```bash
docker pull ghcr.io/sdamaceno/pdfmd-granite-v2-500m:0.11-proof
export PDFMD_GRANITE_SERVER_TOKEN="$(openssl rand -hex 32)"
docker run --rm --network host --read-only \
  --tmpfs /tmp:rw,nosuid,size=768m \
  -e PDFMD_GRANITE_SERVER_TOKEN \
  ghcr.io/sdamaceno/pdfmd-granite-v2-500m:0.11-proof
```

On the same server, call `GET http://127.0.0.1:8765/health` with `Authorization: Bearer $PDFMD_GRANITE_SERVER_TOKEN`. To integrate across hosts, put an approved HTTPS reverse proxy with authentication in front. Never send institutional documents to GitHub Actions. A GitHub Container Registry image is not a persistent server, and this branch does not install a ChatGPT plugin or grant workspace permissions.

Release criteria: inspect actual build logs for `GRANITE_REAL_WARMUP_PASS`, smoke logs for `REAL_SERVER_SMOKE_PASS`, verify image push, and subsequently validate 47/47 pages of ETP in an authorized environment.
