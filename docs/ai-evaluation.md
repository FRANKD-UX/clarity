# Azure inference evaluation — blocked

On 22 December 2026 the application used the authorised existing Azure AI Foundry resource endpoint (`/openai/v1` resource API), existing API-key credential and exact deployment `DeepSeek-V4-Pro`. No resource was created. The application sent only the synthetic Product meeting note with `clarity-extract-1`, a 45-second timeout and a 2,000-token output cap (`max_completion_tokens`). The endpoint and key are omitted here. Presence of settings made health return `aiConfigured: true`; that flag is not proof of provider connectivity or model availability.

| Synthetic note | Live result | Persistence |
|---|---|---|
| [01 · Product meeting](../samples/01-product-meeting.txt) | Application request returned a safe configuration error. One diagnostic request to the same configured model endpoint confirmed Azure HTTP **404**, `DeploymentNotFound`. No model output was returned and no quality claim can be made. | Original was saved as a draft. No analysis was available and no actions could be confirmed. |
| [02 · Voice transcript](../samples/02-voice-transcript.txt) | Not sent after deployment failure was identified. | Covered with an injected fixture in a temporary SQLite workspace. |
| [03 · Personal brain dump](../samples/03-personal-brain-dump.txt) | Not sent after deployment failure was identified. | Covered with an injected fixture in a temporary SQLite workspace. |

### Observed mistake and remediation

There was **no real AI answer to inspect**, so the required observed model mistake remains unavailable. The integration issue observed was the missing deployment. The adapter now surfaces that case explicitly as `AI_DEPLOYMENT_NOT_FOUND` and tells the user to verify endpoint/deployment while retaining the draft. Separately, a deterministic parser test injects a candidate that narrows “next Friday” to “Friday” and marks a “Maybe…” action explicit. The validator leaves the date unset, labels the action a suggestion and deselects it. This is a tested failure mode, not a measured live mistake.

### Resume qualification

1. Verify the selected Azure resource's **model deployment**, exact name and resource API endpoint in Foundry. Use an already authorised deployment; no provider switch is required by this code. Copy `.env.example` to `.env`, enter the verified endpoint/deployment and authorised key, then restart Clarity.
2. On an isolated local workspace, select each synthetic sample in New Note. Choose **Process with AI** once for each. Check every result against [expected observations](../samples/expected.md); record actual summary, candidate titles, literal quotes, assignments, date cues/flags and any human corrections. Confirm each review, reload, and verify the combined actions and source evidence.
3. If none of the three results contains a meaningful error, use at most one separately authorised ambiguous probe. Record the unmodified outcome and any correction. Record a qualified screenshot of the real review. Keep notes and credentials synthetic/private respectively.

The adapter uses the [Azure OpenAI-compatible v1 REST contract](https://learn.microsoft.com/en-us/rest/api/microsoft-foundry/azureopenai/chat) and independently validates JSON. It does not require native structured-output mode, because deployment support for it has not been verified. In particular, successful handling of `max_completion_tokens` on the intended model cannot be inferred from a deployment lookup error.
