import { ArrowUpRight, FileText, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useWorkspace } from '../../app/context'
import { Confirm, ProjectChip } from '../../components/ui'
import { api, messageOf, notePath, segment, type Note } from '../../lib/api'
import { noteTime } from '../../lib/format'

export function NoteList({ notes, allowDelete = false, compact = false }: { notes: Note[]; allowDelete?: boolean; compact?: boolean }) {
  const { projects, settings, today, changed } = useWorkspace()
  const [deleting, setDeleting] = useState<Note>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string>()
  async function remove() {
    if (!deleting || busy) return
    setBusy(true); setError(undefined)
    try { await api(`/notes/${segment(deleting.id)}`, 'DELETE'); setDeleting(undefined); changed('Note deleted') }
    catch (e) { setError(messageOf(e)) } finally { setBusy(false) }
  }
  return <>
    <ul className={`note-list ${compact ? 'compact' : ''}`}>{notes.map(note => <li key={note.id}>
      <Link to={notePath(note)} className="note-row"><FileText size={18} /><strong>{note.title || 'Untitled note'}</strong>
        {!compact && <ProjectChip project={projects.find(project => project.id === note.projectId)} />}
        <small>{note.state === 'draft' ? 'Draft' : note.state === 'review' ? 'Ready for review' : `${note.taskCount} ${note.taskCount === 1 ? 'action' : 'actions'}`}</small>
        <span className="note-time">{noteTime(note.createdAt, settings.timezone, today)}</span><ArrowUpRight className="note-arrow" size={15} />
      </Link>
      {allowDelete && (note.state === 'draft' || note.state === 'review') && <button className="icon-button" title="Delete unconfirmed note" aria-label={`Delete ${note.title || 'untitled note'}`} onClick={() => { setDeleting(note); setError(undefined) }}><Trash2 size={16} /></button>}
    </li>)}</ul>
    {deleting && <Confirm title="Delete unconfirmed note?" text={`“${deleting.title || 'Untitled note'}” and its analysis, if any, will be permanently removed.`} action="Delete note" busy={busy} error={error} danger onClose={() => setDeleting(undefined)} onConfirm={() => void remove()} />}
  </>
}
