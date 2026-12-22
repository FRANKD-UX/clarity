# Delivery log

Execution started on 22 December 2026 at approximately 12:54 SAST. The application, release and evidence were assembled in approximately 48 minutes of elapsed session time, plus the final hosted CI run. Git records the exact commits.

| Milestone | Commit / slice | Executed check, change or issue |
|---|---|---|
| M0 · Contracts | `900b539` | Read the entire handoff, inspected the original design and preserved its bytes. Agreed API/state boundaries and verification plan. Initial health and SQLite smoke exposed a missing nullable field in post-insert serialization; fixed it and replayed draft creation. |
| M1 · Persistence and shell | `0084a6f` | Fresh SQLite, project and populated draft; reopened in a second instance. Built the shared forest/paper shell, Today, capture, settings and responsive drawer. Verified the native API proxy and loopback release. |
| M2 · Extraction and review | `0084a6f` plus verification changes | Exact existing Foundry configuration returned `DeploymentNotFound`; no real answer. Added explicit safe deployment guidance and kept test injection limited to the provider. Verified valid/invalid extraction, original source, review and atomic confirmation against test SQLite. |
| M3 · Organisation | `0084a6f` plus verification changes | Exercised combined actions, project and note archival, priority/due filters and source provenance. Added Unicode case-insensitive search. |
| M4 · Browser and polish | Test suite and screenshots in final tree | Corrected TypeScript helper name collision, ambiguous select names, checkbox feedback and photo readability; checked keyboard focus and six widths. Replaced audit-flagged Vite/router and backend packages with compatible patched pins. See [evidence](acceptance.md). |
| M5 · Release | `main`, see `git rev-parse HEAD` | Built the pinned single-container image and verified restart plus recreation with a retained SQLite volume. Fixed Vite's development proxy Host forwarding so same-origin writes pass the same checks as production. Verified the public checkout. The first hosted run exposed an unsupported `ubuntu-latest`/Playwright combination; pinned the runner to Ubuntu 24.04. [Review and release limits](acceptance.md). |
