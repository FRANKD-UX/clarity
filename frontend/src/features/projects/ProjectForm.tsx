import { useState } from 'react'
import { api, colours, messageOf, segment, type Colour, type Project } from '../../lib/api'
import { words } from '../../lib/format'
import { Dialog, ErrorNotice } from '../../components/ui'

export function ProjectForm({ project, onClose, onSaved }: { project?: Project; onClose: () => void; onSaved: (project: Project) => void }) {
  const [name, setName] = useState(project?.name ?? '')
  const [colour, setColour] = useState<Colour>(project?.colour ?? 'sage')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string>()
  async function save() {
    if (busy) return
    setBusy(true); setError(undefined)
    try { onSaved(await api<Project>(project ? `/projects/${segment(project.id)}` : '/projects', project ? 'PATCH' : 'POST', { name, colour })) }
    catch (e) { setError(messageOf(e)) } finally { setBusy(false) }
  }
  return <Dialog title={project ? 'Edit project' : 'New project'} onClose={() => { if (!busy) onClose() }}>
    <form onSubmit={event => { event.preventDefault(); void save() }} className="form-stack">
      <label>Project name<input value={name} onChange={event => setName(event.target.value)} maxLength={80} required data-autofocus /></label>
      <fieldset><legend>Colour</legend><div className="swatches">{colours.map(item => <label key={item} data-colour={item}><input type="radio" name="project-colour" checked={colour === item} onChange={() => setColour(item)} /><span className="dot" />{words(item)}</label>)}</div></fieldset>
      <ErrorNotice error={error} />
      <div className="form-actions"><button type="button" className="button" onClick={onClose} disabled={busy}>Cancel</button><button className="button primary" disabled={busy || !name.trim()}>{busy ? 'Saving…' : project ? 'Save changes' : 'Create project'}</button></div>
    </form>
  </Dialog>
}
