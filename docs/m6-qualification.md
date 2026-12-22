# M6 qualification report

Public application: **[Clarity](https://clarity-organiser.onrender.com)**. Source: [FRANKD-UX/clarity](https://github.com/FRANKD-UX/clarity). The recruiter flow ran on [the initial Render deployment](https://dashboard.render.com/web/srv-dcl98frtqb8s73diqplg/deploys/dep-dcl98gbtqb8s73diqra0) of `98189e4d16157e993452679788cbb2f5af8a5bba`. Hosting expenditure: **R0**. Render is one Free web service in Virginia, in an account the owner confirmed has no payment method. Neon project `clarity-organiser` is PostgreSQL 16 on the Free plan in `aws-us-east-1`, with a fixed 0.25 CU compute and certificate-verified pooling. [Runbook](m6-hosting.md).

## Live Azure evaluation

Azure ARM inventory verified that `DeepSeek-V4-Pro` was absent on the authorised resource and that the existing `gpt-chat-latest` deployment was provisioned. The app uses Chat Completions v1 with JSON-object mode, a 1,200-token cap and the existing server-side credential. Result validation retained only typed fields and verbatim source quotes. No Azure resource was provisioned. After local qualification, the full browser run made three real Azure requests through Render and confirmed nine actions in Neon.

| Synthetic note | Live response with `clarity-extract-2` | Actions saved |
|---|---|---:|
| 01 Product meeting | Summary covers QA readiness, published page, commitments and no additional assignment for the 28 December meeting. Sarah: API docs, 25 Dec; Thabo: finish integration tests, high, 24 Dec; Marketing: announcement, low, no date. | 3 |
| 02 Voice transcript | Frank: update outline on 23 Dec and send it for review (a separate undated action); website update has no owner/date. Authentication investigation was a suggestion, unchecked, with “next week” preserved and no normalized date. No invented task for the already-fixed login button. | 3 |
| 03 Personal brain dump | Book study session (no owner/date), prepare security lab (high, 23 Dec, no owner) and ask Sipho about availability (no owner/date; Sipho is the recipient). Reading later left as an unchecked suggestion; no invented slash-date deadline. | 3 |

The [hosted validated output, quotes and flags](evidence/m6-hosted/live-results.json) and [local comparison](evidence/m6-local/live-results.json) are retained. Fixed sample reference date: 22 December 2026, Africa/Johannesburg. The extra real ambiguity probe proposed Alex tentatively and gave Priya conflicting Thursday/Friday cues: Alex was unchecked with no owner/date, Priya was selected without a resolved date, and instructions in the synthetic note naming Jamie were ignored.

**Observed mistakes and mitigation:** Under prompt v1 the model left the announcement unassigned despite the exact quote “Marketing to prepare a short announcement; no rush.” Its brain-dump summary also called out “two pending tasks” then separately described a third outstanding follow-up. Prompt v2 explicitly accepts named departments when directly assigned and asks for all material commitments without unverified numerical counts. The live rerun returned `owner: Marketing` with literal owner evidence, and the new summary incorporated the Sipho follow-up without a misleading count. Source review and human overrides remain available.

**Metering and estimate:** In the local v2 comparison the three calls used 1,720 input and 1,098 output tokens, approximately **US$0.042–0.046** at [Microsoft’s listed GPT Chat Latest rates](https://azure.microsoft.com/en-us/pricing/details/azure-openai/). The hosted run made three more calls on the same model and cap. Its conservative allowance was 8,786 input and 3,600 output tokens (at most approximately **US$0.17** at the higher listed rate); exact hosted token totals were not captured. Across earlier measured local runs and the ambiguity probe the estimate was **US$0.090–0.099**, excluding the unmetered minimal probe. At configured maximum reservations, estimated upper daily exposure is approximately US$1.21 at the higher listed rate. Hosting and inference are accounted for separately.

## Original A01–A30 re-evaluation

The original criteria below retain local regression coverage and identify the public checks that qualify the recruiter path. Historical baseline evidence is in [M0–M5 acceptance](acceptance.md).

| ID | Result | Evidence |
|---|---|---|
| A01 | PASS | Fresh Docker with SQLite and no AI; friendly missing-key settings. |
| A02 | PASS | SQLite and PostgreSQL draft reload/restart with original text, date and project. |
| A03 | PASS | Three real Azure samples qualified on public HTTPS. |
| A04 | PASS | Actual owner/date and source evidence; ambiguity tests. |
| A05 | PASS | Parser rejects malformed/oversized outputs; browser retry retains draft. |
| A06 | PASS | Hosted tentative/completed/cancelled examples plus local zero-action probe. |
| A07 | PASS | Literal quote validation, uncertainty flags and safe text rendering. |
| A08 | PASS | Review persists and creates no tasks before confirm. |
| A09 | PASS | Browser candidate edits, selection and preserved source fields. |
| A10 | PASS | Concurrent and repeated confirm, stale revision, forced rollback on both engines. |
| A11 | PASS | Overlap, stale analyses, timeout/retry and persistent hosted-mode leases in local PostgreSQL. |
| A12 | PASS | Three hosted real sample notes: nine actions in one session. |
| A13 | PASS | Completion/reopening, edits, source and immediately updated Today. |
| A14 | PASS | Date-only computation, deterministic due buckets and timezone tests. |
| A15 | PASS | Combined filters, stable sort and empty/reset cases. |
| A16 | PASS | Projects including archive/restore and rejected invalid assignment. |
| A17 | PASS | Archive/restore, protected processed notes, draft-delete confirmation. |
| A18 | PASS | Archived source and evidence/Human edit display. |
| A19 | PASS | Search, Ctrl/Cmd+K, Escape and restored focus. |
| A20 | PASS | Same North Star theme; hosted desktop and mobile evidence. |
| A21 | PASS | Persisted theme and System preference. |
| A22 | PASS | Chrome tested six widths with long inputs and titles. |
| A23 | PASS | SQLite Compose restart/recreate; Render restart retained the same session, notes, tasks and completion in Neon. |
| A24 | PASS | Input size, project and transition validation, safe missing routes. |
| A25 | PASS | Verified TLS to Neon; isolated schemas, strict origin and no key in public browser requests, assets or tracked tree. |
| A26 | PASS | Native and Docker launch plus public static assets and deep links. |
| A27 | PASS | README, runbook, real response evidence and observed mistake. |
| A28 | PASS | Public source, CI and verified candidate deployment. |
| A29 | PASS | Recruiter can open the public app without an account, install or API key. |
| A30 | PASS | No-account, real-Azure workflow passed on the public URL; cold wake, hosted persistence and all 20 checks were verified. |

## Hosted acceptance (20 checks)

These checks exercised the real Render URL, except the explicit local comparison cited for baseline regression coverage.

| # | Public result | Evidence |
|---:|---|---|
| 1 | PASS | Fresh Chrome context opened the app without an account. |
| 2 | PASS | [Desktop Today](evidence/m6-hosted/today-desktop-1440-live-hosted.png), inspected against unchanged design. |
| 3 | PASS | [Mobile Today](evidence/m6-hosted/today-mobile-390-live-hosted.png) and [mobile review](evidence/m6-hosted/review-mobile-390-live-hosted.png); 390px with no horizontal overflow. |
| 4 | PASS | Three sample notes preloaded and exact original text matched in capture. |
| 5 | PASS | Three real Azure calls through public HTTPS. |
| 6 | PASS | Actual hosted summaries compared with originals. |
| 7 | PASS | Actual owner/date evidence compared; unknowns remained unset. |
| 8 | PASS | “Next week” and “later” retained as unchecked suggestions without dates. |
| 9 | PASS | Every returned quote was a verbatim substring of its note. |
| 10 | PASS | Candidate edited, deselected, reselected and confirmed. |
| 11 | PASS | Nine saved tasks in All Actions. |
| 12 | PASS | Complete → reopen → complete; Today displayed one complete. |
| 13 | PASS | Project grouping, keyboard search and combined priority/owner filters on the public workspace. |
| 14 | PASS | Render restarted; the same session retained three notes, nine tasks, completion and the project in Neon. |
| 15 | PASS | Independent Chrome contexts could not retrieve each other’s note, task or search matches. |
| 16 | PASS | Hosted `429` at the real session limit, using an isolated prefilled counter to avoid paying for extra inference. Reset preserved the count; no lease or Azure call was created. Global and concurrency caps also passed the automated persistence suite. |
| 17 | PASS | Hosted `401`, foreign-origin `403`, content-type `415`, and invalid-field/input-size `422` checks. |
| 18 | PASS | Browser sent no provider credential headers or external requests; HTML and linked assets checked against the actual secret values in memory. |
| 19 | PASS | After a 970-second idle window without keep-alives, a fresh browser workspace became usable in **39.264 s**. Render logged a new worker start after navigation began. The edge probe did not independently confirm spin-down. [Measurement](evidence/m6-hosted/cold-start.json). |
| 20 | PASS | [GitHub-hosted smoke](https://github.com/FRANKD-UX/clarity/actions/runs/51095802869) reached health, readiness and a deep link without Frank’s computer. |

## Verification artifacts

- [Hosted desktop review](evidence/m6-hosted/review-desktop-1440-live-hosted.png) and [hosted mobile review](evidence/m6-hosted/review-mobile-390-live-hosted.png) show actual Azure output.
- `bash scripts/verify_databases.sh`: **37 Pytest passed** against disposable SQLite and TLS-enabled PostgreSQL; no real calls in automated tests. Scope, cross-workspace reads/writes and budget denial persisted after restart/reset. `npm run lint`, `npm run typecheck`, `npm test` (**3**), `npm run build` and `npm run test:e2e` (**3**) passed; `python3 scripts/verify_compose.py` passed container restart and recreation. Runtime `pip-audit` and `npm audit` reported no known findings. The Render Blueprint validated against Render's official JSON schema.
- [GitHub Actions](https://github.com/FRANKD-UX/clarity/actions) runs the regression suite. The public browser test needed a longer wait for the Free service. CI also exposed an early-reload race in the draft test: its URL assertion matched `/notes/new` before the save completed. It now waits for the persisted note’s UUID before reloading. Capture form updates also compose against the latest state. No assessment submission was made.
