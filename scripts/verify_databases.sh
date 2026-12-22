#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
certs=$(mktemp -d)
container=''
cleanup() {
  if [[ -n "$container" ]]; then docker stop "$container" >/dev/null || true; fi
  rm -f "$certs/server.key" "$certs/server.crt"
  rmdir "$certs"
}
trap cleanup EXIT

# Trust auth is restricted to a disposable Docker server published only on loopback.
container=$(docker run --rm -d -e POSTGRES_HOST_AUTH_METHOD=trust -p 127.0.0.1::5432 postgres:16-alpine)
for attempt in {1..35}; do
  if docker exec "$container" pg_isready -h 127.0.0.1 -U postgres -q; then break; fi
  sleep 1
done
docker exec "$container" pg_isready -h 127.0.0.1 -U postgres -q
openssl req -x509 -nodes -newkey rsa:2048 -days 1 -subj /CN=localhost \
  -addext subjectAltName=DNS:localhost -keyout "$certs/server.key" -out "$certs/server.crt" 2>/dev/null
docker cp "$certs/server.key" "$container:/tmp/server.key"
docker cp "$certs/server.crt" "$container:/tmp/server.crt"
docker exec -u root "$container" sh -c 'chown postgres:postgres /tmp/server.* && chmod 600 /tmp/server.key'
docker exec "$container" psql -U postgres -q -v ON_ERROR_STOP=1 \
  -c "ALTER SYSTEM SET ssl_cert_file = '/tmp/server.crt'" \
  -c "ALTER SYSTEM SET ssl_key_file = '/tmp/server.key'" \
  -c 'ALTER SYSTEM SET ssl = on' -c 'SELECT pg_reload_conf()' >/dev/null
port=$(docker port "$container" 5432/tcp | cut -d: -f2)
export CLARITY_TEST_POSTGRES="postgresql://postgres@localhost:$port/postgres"
export CLARITY_TEST_POSTGRES_CA="$certs/server.crt"
cd "$root/backend"
"${CLARITY_TEST_PYTHON:-python}" -m pytest "$@"
