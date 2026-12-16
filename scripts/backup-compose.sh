#!/bin/sh
# Invoke with the Compose project and endpoint variables of the running installation.
set -eu
umask 077
destination=${1:?usage: backup-compose.sh DESTINATION}
case "$destination" in /*) ;; *) destination="$PWD/$destination" ;; esac
root=$(CDPATH='' cd -- "$(dirname "$0")/.." && pwd)
cd "$root"
compose() { if command -v docker-compose >/dev/null; then docker-compose "$@"; else docker compose "$@"; fi; }
temp=$(mktemp -d)
worker=$(compose ps -q worker)
web=$(compose ps -q web)
benchmarks=$(compose ps -q benchmarks)
test -n "$worker" && test -n "$web" || { echo "Start both services before capture" >&2; exit 1; }
trap 'rm -rf "$temp"' EXIT
resume() {
    if test -n "$benchmarks"; then compose start benchmarks >&2; fi
    compose start worker web >&2
}
trap 'resume; rm -rf "$temp"' EXIT
compose stop web >&2
if test -n "$benchmarks"; then compose stop benchmarks >&2; fi
compose stop worker >&2
test "$(docker inspect -f '{{.State.ExitCode}}' "$worker")" = 0
image=$(docker inspect -f '{{.Image}}' "$worker")
docker inspect "$worker" | python3 -c 'import sys,json; env=dict(v.split("=",1) for v in json.load(sys.stdin)[0]["Config"]["Env"]); print(json.dumps({k:env[k] for k in ("APP_DB_PATH","CHECKPOINT_DB_PATH","PRIMARY_MODEL","FALLBACK_MODEL","COOKIE_SECURE","OLLAMA_BASE_URL","OTEL_EXPORTER_OTLP_ENDPOINT","CHROMA_PATH")}))' > "$temp/settings.json"
# Copy both databases and all existing WAL sidecars from the stopped volume.
docker run --rm --volumes-from "$worker:ro" --entrypoint sh "$image" -c 'cd /state && test -f app.db && test -f checkpoints.db && tar cf - app.db* checkpoints.db*' > "$temp/state.tar"
tar xf "$temp/state.tar" -C "$temp"
resume
trap 'rm -rf "$temp"' EXIT
"${PYTHON:-python3.11}" scripts/release_backup.py capture "$temp" "$destination" "$image" "$temp/settings.json"
