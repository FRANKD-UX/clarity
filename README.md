# Clarity

Clarity turns notes and pasted transcripts into a reviewed plan. Azure AI Foundry proposes a short summary and evidence-linked actions. You decide what to save, then manage actions from different notes in one workspace.

**[Open the live Clarity demo](https://clarity-organiser.onrender.com).** No sign-in or API key is required. Open a synthetic note in Inbox, choose **Process with AI**, review the suggestions and save your actions. The Free service may take about a minute to wake after idle. Use synthetic notes only; the isolated reviewer session expires after 24 hours and AI requests are bounded. See the [hosted evidence](docs/m6-qualification.md) and [hosting runbook](docs/m6-hosting.md).

![Clarity Today on public HTTPS, populated by the three live synthetic Azure samples](docs/evidence/m6-hosted/today-desktop-1440-live-hosted.png)

## Reviewer resources

[Architecture](docs/architecture.md) · [Acceptance matrix](docs/acceptance.md) · [Hosted qualification](docs/m6-qualification.md) · [Live AI results](docs/evidence/m6-hosted/live-results.json) · [Sample expectations](samples/expected.md)

## Quick start: Docker

Requires Docker with Compose v2. If you already have a checkout, start at `cp` from the repository root:

```sh
git clone https://github.com/FRANKD-UX/clarity.git
cd clarity
cp -n .env.example .env
docker compose up --build -d --wait
curl -fsS http://127.0.0.1:8080/api/health
```

Open **http://127.0.0.1:8080**. A fresh database has no notes or actions. If port 8080 is taken, set `CLARITY_PORT=8180` in `.env` or prefix Compose commands with `CLARITY_PORT=8180`; open the corresponding port. Expected health without AI: `{"storage":"ok","aiConfigured":false,"provider":"Azure AI Foundry"}`.

### Connect an authorised model

In Azure AI Foundry, use your existing resource and verify **Models + endpoints** shows the intended deployment. In `.env` configure:

| Setting | Value |
|---|---|
| `AZURE_AI_BASE_URL` | Resource API URL ending `/openai/v1`, for example `https://YOUR-RESOURCE.openai.azure.com/openai/v1` |
| `AZURE_AI_API_KEY` | An authorised resource key, server-side only |
| `AZURE_AI_DEPLOYMENT` | The exact deployment name on that resource. The M6 live runs used the existing `gpt-chat-latest` deployment. |
| `AZURE_AI_JSON_MODE` | `true` for the verified `gpt-chat-latest` deployment; leave false for a deployment that cannot accept JSON-object mode. |

Run `docker compose up -d --wait` again after changing the environment. `aiConfigured:true` means the values are present and structurally valid. If Process returns deployment not found, check that the deployment really exists on the selected resource. If configuration is rejected, also check the key and v1 endpoint. For timeouts, try a shorter note or adjust `AI_TIMEOUT_SECONDS`; requests are never retried automatically. For SQLite write failures, verify the data directory is writable by the service user. `docker compose down` stops the service and preserves notes; **`down -v` deletes the data**. [Backups and hosting limitations](docs/deployment.md).

### Try the workflow

1. Select **New Note**. Load [Product meeting](samples/01-product-meeting.txt), [Voice transcript](samples/02-voice-transcript.txt), or [Personal brain dump](samples/03-personal-brain-dump.txt). Samples are labelled and never sent automatically. You can optionally create and select a project first.
2. Save a draft, or select **Process with AI** once a deployment is available. Compare the summary and evidence with the source. “Unassigned” and “No date” are valid; suggestions start unchecked. Edit a candidate, select actions, then save the note and actions.
3. Repeat for the other samples. Open **All Actions** to filter and sort the combined list, edit an action or mark it complete. **Today** ranks open actions deterministically and shows real totals. Open the source icon for the original note and any human-edited fields. Archive the note and check that its actions and evidence still open. `Ctrl+K` / `Cmd+K` opens workspace search; Enter searches and Escape closes dialogs and mobile navigation.

Date rules: Clarity resolves ISO dates, day–month–year with a written English month, “today,” “tomorrow” and an unmodified weekday after the capture date. Same-day weekdays, numeric slash dates, yearless dates, conflicting cues and vague dates stay unset. Owners and non-default priorities require quoted support; wording still needs human review. See the [sample expectations](samples/expected.md).

## Native Ubuntu development

Requires Python 3.13 or 3.14 with venv and Node 22. Copy `.env.example` to the project root `.env` if needed; leave `DATABASE_URL` unset for `data/clarity.db`.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 --no-access-log
```

In a second terminal at the repository root:

```sh
cd frontend
npm ci
npm run dev
```

Open **http://127.0.0.1:5173**; Vite proxies `/api` to FastAPI. The versioned SQLite schema is set up automatically. Stop both terminals with Ctrl+C.

## Tests

From the root, after installing both sets of dependencies:

```sh
source .venv/bin/activate
(cd backend && ruff format --check app tests && ruff check app tests && python -m pytest)
cd frontend
npm run lint
npm run typecheck
npm test
npm run build
```

On Ubuntu 24.04, install the bundled browser with `npx playwright install --with-deps chromium`, then run `npm run test:e2e`. The pinned Playwright does not support installing Chromium on Ubuntu 26.04. If Chrome is already installed there, run `CLARITY_BROWSER=/usr/bin/google-chrome npm run test:e2e` (verified locally). Browser tests start the built app with a temporary SQLite database and inject only the provider boundary. Set `CLARITY_EVIDENCE` to an absolute output directory to capture screenshots. See the [acceptance matrix](docs/acceptance.md), [test evidence](docs/evidence/test-results.txt), and [delivery log](docs/delivery-log.md).

## Design and engineering

React, TypeScript, Vite and Tailwind power the UI. FastAPI owns validation and state transitions; SQLAlchemy and local SQLite keep a single-user workspace durable with minimal infrastructure. Production builds serve the SPA and API from one container and origin. The direct Foundry adapter sends one bounded request and has no tools or write access. Reviews preserve the AI candidate separately from user edits; confirming a review is atomic and safe to retry. Focus ordering and calendar arithmetic do not require another model call. These choices reflect this project, not the employer’s internal stack. [Architecture and contracts](docs/architecture.md).

SQLite remains the local default. Public-demo mode requires a dedicated PostgreSQL database with verified TLS, isolates reviewer sessions in separate schemas, and persists request/token budgets in PostgreSQL. The demo uses synthetic samples, 24-hour browser sessions, and an operator-controlled AI switch that defaults to off. [Controls and deployment](docs/m6-hosting.md).

OpenCode assisted implementation, documentation, and test execution from the supplied handoff. Frank supplied the brief and approved visual benchmark; an independent stakeholder review on 22 December 2026 recommended submission after verifying one live extraction, action confirmation, completion and persistence across reload. The [M6 evaluation](docs/m6-qualification.md#live-azure-evaluation) documents actual responses, including an omitted named-department owner and the prompt correction. The [earlier M0–M5 evaluation](docs/ai-evaluation.md) is retained as historical evidence.

Clarity is a local single-user workspace: its database is unencrypted, and only the current note and capture details are sent to Azure when you explicitly process it. Keep the service bound to localhost, protect the database and backup, and keep credentials out of Git and frontend configuration. The MVP does not provide transcription, team sharing or calendar integration. Future improvements could include authenticated collaboration, deduplication across notes with user control, and richer locale-aware date handling.

Software: [MIT](LICENSE). See [asset credits and separate licenses](design/ASSETS.md) for the photograph, fonts, icons and reference artwork.
