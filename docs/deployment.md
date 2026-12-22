# Run, retain data, and deploy

Local Docker Compose is the release path. By default only `127.0.0.1:8080` is published. Set `CLARITY_PORT=8180` if port 8080 is in use; use the same port in the URL, health check and subsequent Compose commands. The app runs as a non-root user and keeps a versioned SQLite database in the named `clarity-data` volume. `docker compose down` keeps the volume; **`docker compose down -v` destroys it**.

Before copying a database, stop the service. For native development, copy `data/clarity.db` while stopped. With Compose, copy from the stopped container before removing it: `docker compose stop`, then `docker compose cp clarity:/data/clarity.db ./clarity-backup.db`. Restart with `docker compose up -d`. Protect that backup just as you would the original notes.

Configuration and troubleshooting are in the [README](../README.md). The API serves the compiled SPA and static fonts/photo from the same origin. `GET /api/health` checks storage; the Azure connection is only tested on a deliberate Process request. The image includes no private data, sample seed database or test provider. No public application URL was created.

An external evaluation environment would need HTTPS, reviewer authentication at the edge, a configured allowed host and trusted proxy scheme, private filesystem-backed writable persistence, one process/replica, a bounded model budget and traffic limits, and an isolated synthetic-only workspace. Check the selected platform's storage and proxy behavior before adapting the image or routes. Test a draft, a real extraction, deep links, and a restart with retained volume; rollback by restoring the previous image and a compatible stopped-volume backup. This single-user local release should not be exposed on an anonymous public host.
