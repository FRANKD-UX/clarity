import { Monitor, Moon, Sun } from 'lucide-react'
import { useState } from 'react'
import { useWorkspace } from '../app/context'
import { useDemo } from '../app/demo'
import { Confirm, ErrorNotice, Loading, PageIntro } from '../components/ui'
import { api, messageOf, type Health, type Settings as Preferences, type Theme } from '../lib/api'
import { words } from '../lib/format'
import { useResource } from '../lib/hooks'

const themes = [{ theme: 'system', icon: Monitor }, { theme: 'light', icon: Sun }, { theme: 'dark', icon: Moon }] as const

export function Settings() {
  const { settings, changed, updateSettings } = useWorkspace()
  const { demo } = useDemo()
  const [values, setValues] = useState(settings)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string>()
  const [resetting, setResetting] = useState(false)
  const health = useResource<Health>('/health')
  async function save() {
    if (busy) return
    setBusy(true); setError(undefined)
    try {
      const { displayName, timezone, theme } = await api<Preferences>('/settings', 'PATCH', { displayName: values.displayName, timezone: values.timezone, theme: values.theme })
      const saved = { displayName, timezone, theme }; setValues(saved); updateSettings(saved); changed('Settings saved')
    } catch (e) { setError(messageOf(e)) } finally { setBusy(false) }
  }
  async function reset() {
    if (busy) return
    setBusy(true); setError(undefined)
    try { await api('/demo/reset', 'POST'); window.location.assign('/') }
    catch (e) { setError(messageOf(e)); setBusy(false) }
  }
  return <div className="settings-wrap">
    <PageIntro title="Settings" eyebrow="Personal workspace" description="Make Clarity feel at home in your day." />
    <form className="surface settings-panel form-stack" onSubmit={event => { event.preventDefault(); void save() }}>
      <h2>Workspace</h2>
      <div className="field-grid"><label>Display name<input value={values.displayName} maxLength={80} required onChange={event => setValues({ ...values, displayName: event.target.value })} /></label>
        <label>Timezone<input value={values.timezone} maxLength={80} required onChange={event => setValues({ ...values, timezone: event.target.value })} aria-describedby="zone-help" /><small id="zone-help">Use an IANA name, e.g. Africa/Johannesburg.</small></label></div>
      <fieldset><legend>Appearance</legend><div className="theme-options">{themes.map(({ theme, icon: Icon }) => <label key={theme}><input type="radio" name="theme" value={theme} checked={values.theme === theme} onChange={event => setValues({ ...values, theme: event.target.value as Theme })} /><Icon size={17} />{words(theme)}</label>)}</div></fieldset>
      <ErrorNotice error={error} /><div className="form-actions"><button className="button primary" disabled={busy || !values.displayName.trim() || !values.timezone.trim()}>{busy ? 'Saving…' : 'Save settings'}</button></div>
    </form>
    <section className="surface settings-panel"><h2>AI and privacy</h2><ErrorNotice error={health.error} retry={health.retry} />{!health.data && !health.error && <Loading text="Checking AI configuration…" />}
      {health.data && <p className="callout"><strong>{health.data.aiConfigured ? `${health.data.provider} settings are present` : demo ? 'AI extraction is unavailable' : 'Azure AI is not configured'}</strong>{health.data.aiConfigured ? ' · Connection is checked when you process a note.' : !demo && ' · Add the approved Azure base URL, API key and deployment to the server environment, then restart Clarity.'}</p>}
      <p>{demo ? 'This private browser session expires after 24 hours. Use synthetic notes only. AI availability is subject to daily limits.' : 'Your workspace is stored in a local, unencrypted SQLite database.'} Only the current note and its capture details are sent to the configured service when you choose Process with AI. Review all AI suggestions before saving.</p>
    </section>
    {demo && <section className="surface settings-panel"><h2>Demo data</h2><p>This restores the three synthetic sample drafts and clears this workspace only.</p><div className="form-actions"><button type="button" className="button" onClick={() => { setError(undefined); setResetting(true) }}>Reset demo data</button></div></section>}
    {resetting && <Confirm title="Reset this demo?" text="This removes notes, actions, projects and settings in this browser’s demo. AI limits do not reset." action="Reset demo" danger busy={busy} error={error} onClose={() => { setResetting(false); setError(undefined) }} onConfirm={() => void reset()} />}
  </div>
}
