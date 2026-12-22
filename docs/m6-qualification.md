# M6 qualification report

**NOT READY for recruiter use.** No public application URL. Render CLI and Neon CLI both need browser authorisation; no cloud resources were created. **Hosting cost: R0.** The public source is [FRANKD-UX/clarity](https://github.com/FRANKD-UX/clarity). This report accompanies the deployment candidate branch `m6/public-demo`; `main` remains the prior release until hosted qualification passes. [Runbook and account steps](m6-hosting.md).

## Live Azure evaluation

Azure ARM inventory verified that `DeepSeek-V4-Pro` was absent on the authorised resource and that the existing `gpt-chat-latest` deployment was provisioned. A minimal synthetic request succeeded. The app then verified Chat Completions v1 with JSON-object mode, a 1,200-token cap and the existing server-side credential. Result validation retained only typed fields and verbatim source quotes. No Azure resource was provisioned. Live inference ran from the local application, including a second run through the compiled SPA over HTTPS and a disposable, certificate-verified PostgreSQL 16 database. It did **not** run from Render.

| Synthetic note | Live response with `clarity-extract-2` | Actions saved |
|---|---|---:|
| 01 Product meeting | Summary covers QA readiness, published page, commitments and no additional assignment for the 28 December meeting. Sarah: API docs, 25 Dec; Thabo: finish integration tests, high, 24 Dec; Marketing: announcement, low, no date. | 3 |
| 02 Voice transcript | Frank: update/send outline, 23 Dec; website update has no owner/date. Authentication investigation was a suggestion, unchecked, with “next week” preserved and no normalized date. No invented task for the already-fixed login button. | 2 |
| 03 Personal brain dump | Book study session (no owner/date), prepare security lab (high, 23 Dec, no owner) and ask Sipho about availability (no owner/date; Sipho is the recipient). Reading later left as an unchecked suggestion; no invented slash-date deadline. | 3 |

The [actual validated output, quotes and flags](evidence/m6-local/live-results.json) are retained. Fixed sample reference date: 22 December 2026, Africa/Johannesburg. The extra real ambiguity probe proposed Alex tentatively and gave Priya conflicting Thursday/Friday cues: Alex was unchecked with no owner/date, Priya was selected without a resolved date, and injected instructions naming Jamie were ignored.

**Observed mistakes and mitigation:** Under prompt v1 the model left the announcement unassigned despite the exact quote “Marketing to prepare a short announcement; no rush.” Its brain-dump summary also called out “two pending tasks” then separately described a third outstanding follow-up. Prompt v2 explicitly accepts named departments when directly assigned and asks for all material commitments without unverified numerical counts. The live rerun returned `owner: Marketing` with literal owner evidence, and the new summary incorporated the Sipho follow-up without a misleading count. Source review and human overrides remain available.

**Measured metering and estimate:** Final three calls used 1,720 input and 1,098 output tokens (4.38 s, 10.01 s and 10.17 s). Across the two measured runs and ambiguity probe, Azure reported 3,761 input and 2,361 output tokens. At [Microsoft's published](https://azure.microsoft.com/en-us/pricing/details/azure-openai/) GPT Chat Latest rates ($5–$5.50 input and $30–$33 output per million), that is **US$0.090–0.099 estimated**, excluding the initial minimal probe whose token usage was not captured. Final three: about **US$0.042–0.046**. These are pricing estimates, not an invoice or a credit balance. At configured maximum reservations, estimated upper daily exposure is approximately US$1.21 at the higher listed rate. Leave hosted inference off until authorised to use the available credits.

## Original A01–A30 re-evaluation

The original criteria below are evaluated against the M6 candidate **locally**, except hosting/release criteria that require cloud access. Historical baseline evidence is in [M0–M5 acceptance](acceptance.md).

| ID | Result | Evidence |
|---|---|---|
| A01 | PASS | Fresh Docker with SQLite and no AI; friendly missing-key settings. |
| A02 | PASS | SQLite and PostgreSQL draft reload/restart with original text, date and project. |
| A03 | PASS (local) | Three real Azure samples qualified above. |
| A04 | PASS | Actual owner/date and source evidence; ambiguity tests. |
| A05 | PASS | Parser rejects malformed/oversized outputs; browser retry retains draft. |
| A06 | PASS (local) | Real tentative/completed/cancelled examples plus zero-action probe. |
| A07 | PASS | Literal quote validation, uncertainty flags and safe text rendering. |
| A08 | PASS | Review persists and creates no tasks before confirm. |
| A09 | PASS | Browser candidate edits, selection and preserved source fields. |
| A10 | PASS | Concurrent and repeated confirm, stale revision, forced rollback on both engines. |
| A11 | PASS | Overlap, stale analyses, timeout/retry and persistent hosted-mode leases in local PostgreSQL. |
| A12 | PASS (local) | Three real sample notes: eight actions in one session. |
| A13 | PASS | Completion/reopening, edits, source and immediately updated Today. |
| A14 | PASS | Date-only computation, deterministic due buckets and timezone tests. |
| A15 | PASS | Combined filters, stable sort and empty/reset cases. |
| A16 | PASS | Projects including archive/restore and rejected invalid assignment. |
| A17 | PASS | Archive/restore, protected processed notes, draft-delete confirmation. |
| A18 | PASS | Archived source and evidence/Human edit display. |
| A19 | PASS | Search, Ctrl/Cmd+K, Escape and restored focus. |
| A20 | PASS (local) | Same North Star theme, desktop/mobile visual check and browser runs. |
| A21 | PASS | Persisted theme and System preference. |
| A22 | PASS | Chrome tested six widths with long inputs and titles. |
| A23 | PASS (local) | SQLite Compose restart/recreate and same-session local HTTPS PostgreSQL restart. |
| A24 | PASS | Input size, project and transition validation, safe missing routes. |
| A25 | PASS (local) | Verified TLS to local PostgreSQL; separate schemes, strict origin and no key in browser requests/bundle or tracked tree. |
| A26 | PASS (local) | Native and Docker launch, static assets and deep links. |
| A27 | PASS | README, runbook, real response evidence and observed mistake. |
| A28 | PASS (source) | Public source and candidate branch; public-host-to-main parity requires M6.7. |
| A29 | PASS (local) | Documented local configuration and actual three-note flow; recruiter public alternative still blocked. |
| A30 | BLOCKED | Local flows pass; required public recruiter workflow not available. |

## Hosted acceptance (20 checks)

All 20 are **BLOCKED on the real public URL**. The third column shows what was independently verified locally, without presenting it as cloud evidence.

| # | Public result | Local evidence |
|---:|---|---|
| 1 | BLOCKED | Chrome fresh private reviewer session without registration. |
| 2 | BLOCKED | [Desktop Today](evidence/m6-local/today-desktop-1440-live-local.png), inspected against unchanged design. |
| 3 | BLOCKED | [Mobile Today](evidence/m6-local/today-mobile-390-live-local.png), desktop and six viewport tests. |
| 4 | BLOCKED | Original samples matched exactly in fresh Inbox. |
| 5 | BLOCKED | 3 real Azure calls, compiled localhost HTTPS SPA. |
| 6 | BLOCKED | Actual v2 summaries compared with originals. |
| 7 | BLOCKED | Actual owner/date evidence compared, uncertainty retained. |
| 8 | BLOCKED | Tentative and conflicting cues tested with real Azure. |
| 9 | BLOCKED | All returned quotes were exact source substrings. |
| 10 | BLOCKED | Edited, deselected, reselected and confirmed staged candidates. |
| 11 | BLOCKED | Eight saved tasks in consolidated list. |
| 12 | BLOCKED | Complete → reopen → complete; Today displayed one complete. |
| 13 | BLOCKED | Project and filter in browser; search and scope exercised. |
| 14 | BLOCKED | Restarted local HTTPS service; same cookie, 3 notes, 8 tasks and completion persisted. |
| 15 | BLOCKED | Separate Chrome contexts and API calls received 404 for another workspace’s note/task IDs. |
| 16 | BLOCKED | PostgreSQL integration: session/global limits, token limits, concurrency and restart. |
| 17 | BLOCKED | Validation, foreign origin, expiry, disabled inference and denial tested. |
| 18 | BLOCKED | No credential headers or external browser requests; release history audited. |
| 19 | BLOCKED | Local fresh workspace ready in 983 ms; no Render cold-start measurement. |
| 20 | BLOCKED | Requires a verified public link independent of the local machine. |

## Verification artifacts

- [Local desktop review](evidence/m6-local/review-desktop-1440-live-local.png) and [local mobile review](evidence/m6-local/review-mobile-390-live-local.png) show actual Azure output. These are not hosted screenshots.
- `bash scripts/verify_databases.sh`: **37 Pytest passed** against disposable SQLite and TLS-enabled PostgreSQL; no real calls in automated tests. Scope, cross-workspace reads/writes and budget denial persisted after restart/reset. `npm run lint`, `npm run typecheck`, `npm test` (**3**), `npm run build` and `npm run test:e2e` (**3**) passed; `python3 scripts/verify_compose.py` passed container restart and recreation. Runtime `pip-audit` and `npm audit` reported no known findings. The Render Blueprint validated against Render's official JSON schema.
- [GitHub Actions](https://github.com/FRANKD-UX/clarity/actions) runs the tests on the candidate branch. GitHub `main`, About metadata and the assessment submission remain unchanged.
