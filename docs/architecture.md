# Clarity architecture and contracts

```text
Browser (React / Vite) -> same-origin /api (FastAPI)
                              |-> SQLAlchemy -> local SQLite
                              `-> Azure Foundry chat completion (Process only)
```

HTTP uses camelCase and structured `{error:{code,message,retryable}}` errors. The model boundary uses its own strict snake_case schema. See the machine-readable OpenAPI document at `/openapi.json` and the endpoint and state definitions in [the implementation specification](IMPLEMENTATION.md#6-http-contract). Start as a draft; analysis stages review, never tasks. Confirmation updates the note and inserts selected tasks in one transaction. Original note and candidate evidence remain immutable after confirmation. Archiving preserves source links and task visibility. Settings timezone affects workspace today and new captures; stored deadlines are calendar dates.

SQLite is appropriate for a single local reviewer. The API uses explicit write transactions, revision checks and a per-note in-process inference guard; no write lock spans a provider call. Use one worker. There is no authentication boundary outside localhost, and backups are filesystem copies taken with the service stopped. See [acceptance](acceptance.md) for evidence and limits.
