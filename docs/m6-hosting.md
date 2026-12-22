# Clarity hosted demo runbook

The public [Clarity demo](https://clarity-organiser.onrender.com) uses one **Render Free Docker web service**, one dedicated **Neon Free PostgreSQL project**, and an existing **Azure AI Foundry** deployment. GitHub builds and tests the same source. SQLite remains the local development default; do not copy the local SQLite file into the demo.

## Accounts and free plans

Both CLIs require owner approval in a browser:

```sh
~/.local/bin/render login
npx --yes neon@9.22.5 login
```

Use a Neon **Free** organisation, and a Render workspace **without a payment method** so consumption beyond the included Render build/bandwidth quotas suspends service or builds rather than incurring charges. If sign-up is required, use [Render](https://dashboard.render.com/register) and [Neon](https://console.neon.tech/), and decline trials and upgrades. If Render requests GitHub approval, grant the integration access to **FRANKD-UX/clarity** only. Do not send keys or connection strings in chat.

Verify the actual plans in each account before provisioning. [Render Free documentation](https://render.com/docs/free) lists 750 included instance-hours/workspace/month, ephemeral storage, spin-down after 15 minutes without inbound traffic and a typical wake time of about one minute. Its Docker service is 512 MB, 0.1 CPU. [Neon Free documentation](https://neon.com/docs/introduction/plans) lists $0, 100 CU-hours, 1 GB storage and 5 GB egress per project; compute suspends after 5 minutes idle. Those are provider allowances, not measured performance on Clarity.

## Deployment sequence

1. After authorisation, verify the Free organisation and create a new dedicated database/project named for Clarity in a region near Render Virginia (for example Neon `aws-us-east-1` if available in the chosen Free organisation). Check existing names before creating. Choose PostgreSQL 16 and a smallest verified Free compute range. The Neon CLI `projects create --org-id … --name … --region-id … --pg-version 16 --no-secrets` suppresses credentials in creation output. Use a dedicated database owner that can create/drop schemas within that database.
2. Create a Blueprint from [`render.yaml`](../render.yaml) on `m6/public-demo` after branch CI passes. Verify the render plan says `free`, with no disk, add-ons or custom domain. If the suggested service name is already in use, select another unoccupied name without attaching to an existing service. The Dockerfile binds its one Uvicorn process to `0.0.0.0:$PORT`; FastAPI serves the compiled app and deep links. Render supplies `RENDER_EXTERNAL_URL` to define the accepted HTTPS origin/host. Render checks `/api/ready` (startup migrations must finish before serving); use `/api/health` on demand to exercise PostgreSQL and check configuration. The readiness probe does not ping Neon continuously.
3. Set `DATABASE_URL` (Neon pooled PostgreSQL URL), `AZURE_AI_BASE_URL` (verified resource v1 URL) and `AZURE_AI_API_KEY` through Render's secure Environment screen. No Vite variables, GitHub secrets, shell command arguments, or build arguments are needed for these. The Blueprint selects `APP_ENV=demo`, `AZURE_AI_DEPLOYMENT=gpt-chat-latest`, `AZURE_AI_JSON_MODE=true`. The app enforces `sslmode=verify-full`, disables driver prepared statements for transaction pooling, uses four connections without overflow and fails startup instead of falling back to SQLite. Use `AI_ENABLED=true` in the service environment only when ready to spend the authorised inference quota.
4. Confirm HTTPS and the service's commit in the Render Deploys view. From the frontend, after `npm ci`, run the qualification script against the verified URL (uses the real model, three deliberate sample calls):

   ```sh
   CLARITY_QUALIFICATION_ORIGIN=https://clarity-organiser.onrender.com \
   CLARITY_QUALIFICATION_DIR=/absolute/path/to/synthetic-evidence \
   node scripts/qualify-demo.mjs
   ```

   For an installed browser such as Chrome use `CLARITY_BROWSER=/usr/bin/google-chrome`; otherwise install Playwright Chromium on a supported OS. Inspect the raw results for source and ambiguity accuracy; then verify Render restart/redeploy, quota behavior, and a real wake-up after idle. Do not use scheduled traffic as a keep-alive. Record the application URL only after it is verified. Merge after all required checks pass, point the service at `main`, verify the deployed public commit, and update the repository About URL and README.

## Isolation, migrations and limits

- A same-origin bootstrap assigns an opaque 24-hour `__Host-clarity` cookie (`Secure`, `HttpOnly`, `SameSite=Lax`). PostgreSQL stores only its hash. All workspace APIs resolve the cookie to a registered schema, and SQLAlchemy qualifies every application table there. Anonymous health/readiness expose neither workspace data nor secrets. Public writes require the exact HTTPS origin. Users get the three original sample drafts, not preconfirmed actions.
- Versioned schema initialization runs transactionally under PostgreSQL advisory locks. Hosted registry tables are in `clarity_control`; every reviewer has a separately named schema. SQLite continues with its existing version-1 format. An unknown version fails closed; future shape changes need explicit versioned migrations. Review confirmations share the per-workspace write lock and retain task/candidate uniqueness. Quota leases and counters have separate transactional locks and persist across instance restarts. Expired schemas are dropped when new demo sessions are opened; distinguish expiry from immediate deletion. Settings **Reset demo data** deletes only that session’s data and reseeds the drafts; it retains the budget.
- Limits: 48 active workspaces; 32 notes, 16 projects and 160 tasks per workspace; 10,000 characters/note. 8 Azure requests/session/day, 20 globally/day, up to 2 concurrent globally, 75,000 conservative input-token reservations and 24,000 maximum output tokens globally per UTC day. Maximum 1,200 output tokens/request, 45 seconds wall-clock, and 256 KB upstream body. Failed upstream attempts still consume their reservation. One anonymous browser can create another session, so the shared budget remains the final bound; anonymous exhaustion of shared capacity is possible. Reviewers should use synthetic notes only. This is a bounded demo, not long-term private storage.

## Disable or shut down

- **Disable AI:** Render → service → **Environment** → `AI_ENABLED=false` → save and deploy. Check `/api/health` has `aiConfigured:false`, and a valid synthetic extraction returns `AI_DISABLED` while the draft remains saved. In-flight requests can finish or time out; suspending the service is the way to stop new public access immediately.
- **Stop serving:** **Suspend Service** in Render settings. Leave the Neon project in place unless authorised to delete its data. After suspension, revoke or remove only credentials created exclusively for Clarity; leave shared Azure credentials intact. Deleting the dedicated Neon project is destructive; obtain explicit approval before deletion. Free plans are meant to suspend or stop accepting work when limits are hit, not trigger upgrades.
