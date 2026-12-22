# Acceptance and delivery evidence

> Historical M0–M5 baseline. See the [current M6 public release acceptance](m6-qualification.md) for the live Azure results and the current A01–A30 decisions.

**Status: NOT READY.** Azure AI Foundry returned `DeploymentNotFound` for the authorised `DeepSeek-V4-Pro` configuration. The local application is available for stakeholder inspection, but there was no real model answer, three-note live evaluation or observed model mistake. The tests below inject a provider only at the inference boundary and exercise the real application, API and SQLite storage. Test data and outputs are synthetic. No public app was deployed and no submission was made.

Public source: [FRANKD-UX/clarity](https://github.com/FRANKD-UX/clarity), branch `main`; use `git rev-parse HEAD` for the exact revision of this handoff and [Actions](https://github.com/FRANKD-UX/clarity/actions) for CI by revision. Review machine: `~/RiderProjects/clarity`, at [localhost:8180](http://127.0.0.1:8180) because 8080 was occupied. See [README](../README.md) for exact Docker and native commands. Health with no key is `{"storage":"ok","aiConfigured":false,"provider":"Azure AI Foundry"}`. Stop the reviewer container with `CLARITY_PORT=8180 docker compose down` from the repository root.

## A01–A30

IDs refer to the [full acceptance criteria](IMPLEMENTATION.md#10-verification-strategy-and-definition-of-done). See [command results](evidence/test-results.txt), [browser tests](../frontend/e2e/workspace.spec.ts), [SQLite/API tests](../backend/tests/test_workspace.py), [extraction tests](../backend/tests/test_extraction.py) and the [Compose smoke](../scripts/verify_compose.py).

| ID | Status | Evidence and scope |
|---|---|---|
| A01 | PASS | Fresh Compose workspace, local health, empty Today and missing AI guidance. |
| A02 | PASS | Browser draft reload retains text/date/project and Inbox count; API opens it through a new application instance. |
| A03 | BLOCKED | Azure `404 DeploymentNotFound`. No sample received live inference output. [Evaluation](ai-evaluation.md). |
| A04 | PASS | Date/owner/priority post-validation tests, supported and unknown values visible in [review](evidence/screenshots/review-light-desktop-1440-fixture.png). |
| A05 | PASS | API malformed/oversize output, retry buttons and retained draft in [browser error evidence](evidence/screenshots/capture-light-desktop-1440-malformed-retry-fixture.png). |
| A06 | BLOCKED | Fixture tests pass for zero actions, unchecked tentative items and avoided completed/cancelled tasks. Real semantic evaluation is blocked by A03. |
| A07 | PASS | Exact quote matching, invalid fields cleared/downgraded, omitted-quote warning, escaped HTML in Chromium. |
| A08 | PASS | Browser reload reopens saved analysis; queried tasks are empty until confirm. |
| A09 | PASS | Browser edits five fields, deselects an explicit candidate and opts in a suggestion; original fields/evidence verified through the API and UI. |
| A10 | PASS | Concurrent retry, stale revision, injected SQLite insert failure/transaction rollback, and no task resurrection. |
| A11 | PASS | API blocks overlapping requests, rejects stale results after a concurrent edit, and preserves drafts across timeout and explicit retry. |
| A12 | PASS | Same browser workspace confirms all three synthetic fixtures and shows eight combined actions after intentional review choices. |
| A13 | PASS | Browser edits due date, completes, reloads/reopens, and checks updated Today counts and source. |
| A14 | PASS | Frozen workspace date API focus/bucket checks, date parser edge fixtures, timezone rollover and date-only display tests. |
| A15 | PASS | Browser combines status, project, priority, due, owner, sort and search; checks zero and reset results. |
| A16 | PASS | Project create/rename/colour/archive/restore in browser, new archived assignment rejected by API. |
| A17 | PASS | Browser Archive, restore and draft-delete confirmation; API rejects processed deletion and preserves task links. |
| A18 | PASS | Browser opens archived source from an action and displays the literal quote and extracted-vs-saved fields. |
| A19 | PASS | `Ctrl+K`, Enter and Escape, focus restoration and grouped matches; Unicode/casefold search API test. |
| A20 | PASS | Inspected desktop and mobile screenshots against the [North Star](../design/Clarity%20Productivity%20Dashboard%20UI%20Showcase.png). Scoped to visual review and tested focus/readability; no blanket WCAG certification. |
| A21 | PASS | Browser persists Dark across navigation/reload and switches automatically with OS color scheme in System mode. |
| A22 | PASS | Chromium 360/390/768/1024/1440/1536 px: no horizontal page overflow, 160-character title and 20,000-character note/editor/review, keyboard drawer/search. |
| A23 | PASS | Isolated Compose service restarted and recreated with its named volume; confirmed synthetic note/actions, completion, settings and project retained. |
| A24 | PASS | API invalid states, formats, origin, size, unknown fields, unknown paths, missing config. |
| A25 | PASS | Loopback Compose and Vite, non-root container, dependency/secret audit, safe provider errors, no request access logs and rendered source text. |
| A26 | PASS | Production image serves SPA deep links and API; native Vite development proxy serves health and accepts a same-origin draft. |
| A27 | PASS | README covers both launch paths, workflow, engineering decisions, AI usage, limitations and the observed live-test blocker; no fabricated mistake. |
| A28 | PASS | Public [GitHub repository](https://github.com/FRANKD-UX/clarity), [CI by revision](https://github.com/FRANKD-UX/clarity/actions), clean tracked release and history audit. The final handoff reports the verified SHA and CI run. |
| A29 | BLOCKED | Clean local setup works, but live sample output needs an available authorised deployment. |
| A30 | BLOCKED | Fixture walkthrough passes. The required real AI portion remains unverified. |

## Visual evidence

| Area | Running-application screenshots |
|---|---|
| Today | [Desktop light](evidence/screenshots/today-light-desktop-1440-fixture.png) · [Desktop dark](evidence/screenshots/today-dark-desktop-1440-fixture.png) · [Mobile light](evidence/screenshots/today-light-mobile-390-fixture.png) · [Empty workspace](evidence/screenshots/today-light-desktop-1440-empty.png) |
| Capture | [Desktop editor](evidence/screenshots/capture-light-desktop-1440-sample.png) · [Rate limit/retry](evidence/screenshots/capture-light-desktop-1440-provider-retry-fixture.png) · [Malformed response/retry](evidence/screenshots/capture-light-desktop-1440-malformed-retry-fixture.png) |
| Review | [Desktop source and uncertainty](evidence/screenshots/review-light-desktop-1440-fixture.png) · [Mobile](evidence/screenshots/review-light-mobile-390-fixture.png) |
| Organise | [All Actions](evidence/screenshots/actions-light-desktop-1440-fixture.png) · [Project notes/actions](evidence/screenshots/project-light-desktop-1440-fixture.png) · [Archive](evidence/screenshots/archive-light-desktop-1440-fixture.png) · [Dark settings](evidence/screenshots/settings-dark-desktop-1440-fixture.png) · [Release without a key](evidence/screenshots/settings-light-desktop-1440-no-key.png) |

The North Star is translated to a browser viewport without mock window chrome. The photograph is a licensed Dolomites crop; visual checks led to a stronger left/bottom fade for greeting legibility, closer right-rail alignment, and a shorter editor so its controls fit the desktop viewport. Browser failures led to explicit select names and immediate checkbox feedback while a write completes. Mobile stacks the dashboard rail and gives source text an expandable review panel. See [asset attribution](../design/ASSETS.md). No video was created.

To complete qualification, verify the intended Azure deployment and follow the [three-sample live walkthrough](ai-evaluation.md#resume-qualification). The README and [deployment notes](deployment.md) document the local single-user, unencrypted SQLite boundary.
