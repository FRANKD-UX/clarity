import { CalendarDays, FileText, Flag, MoreHorizontal, Pencil, Trash2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useWorkspace } from '../../app/context'
import { Confirm, Dialog, ErrorNotice, ProjectChip } from '../../components/ui'
import { api, messageOf, segment, type Task, type TaskFields as Fields } from '../../lib/api'
import { dueLabel, words } from '../../lib/format'
import { TaskFields } from './TaskFields'

export function taskFields(task: Fields): Fields {
  return { title: task.title, owner: task.owner, dueDate: task.dueDate, priority: task.priority, projectId: task.projectId }
}

export function PriorityLabel({ priority }: { priority: Task['priority'] }) {
  return <span className={`priority priority-${priority}`}>{words(priority)}</span>
}

export function TaskList({ tasks, compact = false, highlight }: { tasks: Task[]; compact?: boolean; highlight?: string | null }) {
  return <ul className="task-list">{tasks.map(task => <TaskRow key={task.id} task={task} compact={compact} highlighted={task.id === highlight} />)}</ul>
}

function TaskRow({ task, compact, highlighted }: { task: Task; compact: boolean; highlighted: boolean }) {
  const { projects, today, changed } = useWorkspace()
  const [dialog, setDialog] = useState<'edit' | 'delete'>()
  const [values, setValues] = useState<Fields>(taskFields(task))
  const [error, setError] = useState<string>()
  const [busy, setBusy] = useState(false)
  const [pending, setPending] = useState<Task['status']>()
  const menu = useRef<HTMLDetailsElement>(null)
  const complete = (pending ?? task.status) === 'completed'
  useEffect(() => { setPending(undefined) }, [task.status])
  const importantDate = !!task.dueDate && task.dueDate <= today && !complete
  const DateIcon = importantDate ? Flag : CalendarDays
  const source = `/notes/${segment(task.noteId)}?source=${segment(task.id)}`

  async function change(method: 'PATCH' | 'DELETE', payload: unknown, success: string) {
    if (busy) return
    setBusy(true); setError(undefined)
    try { await api(`/tasks/${segment(task.id)}`, method, payload); setDialog(undefined); changed(success) }
    catch (e) { setPending(undefined); setError(messageOf(e)) } finally { setBusy(false) }
  }
  function toggle() {
    if (pending || busy) return
    const status = complete ? 'open' : 'completed'
    setPending(status)
    void change('PATCH', { status }, complete ? 'Action reopened' : 'Action completed')
  }
  function choose(next: 'edit' | 'delete') { setValues(taskFields(task)); setError(undefined); menu.current?.removeAttribute('open'); setDialog(next) }

  return <li className={`task-row ${compact ? 'compact' : ''} ${complete ? 'completed' : ''} ${highlighted ? 'highlighted' : ''}`}>
    <div className="task-main">
      <input type="checkbox" aria-label={`${complete ? 'Reopen' : 'Complete'} ${task.title}`} checked={complete} disabled={busy || !!pending} onChange={toggle} />
      <div className="task-title-group"><button className="text-button task-title" onClick={() => choose('edit')} title="Edit action">{task.title}</button><ProjectChip project={projects.find(project => project.id === task.projectId)} /></div>
      {!compact && <span className="task-owner muted">{task.owner || 'Unassigned'}</span>}
      <span className={`due ${importantDate ? 'due-important' : ''}`}><DateIcon size={15} />{dueLabel(task.dueDate, today)}</span>
      {(!compact || task.priority === 'high') && <PriorityLabel priority={task.priority} />}
      {!compact && <Link className="icon-button task-source" to={source} aria-label={`View source for ${task.title}`} title="View source"><FileText size={17} /></Link>}
      <details className="row-menu" ref={menu} onBlur={event => { if (event.relatedTarget && !event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false }} onKeyDown={event => {
        if (event.key === 'Escape' && event.currentTarget.open) { event.stopPropagation(); event.currentTarget.open = false; event.currentTarget.querySelector('summary')?.focus() }
      }}><summary className="icon-button" aria-label={`Options for ${task.title}`} title="Action options"><MoreHorizontal size={20} /></summary>
        <div className="menu-items"><button onClick={() => choose('edit')}><Pencil size={15} />Edit action</button><Link to={source} onClick={() => menu.current?.removeAttribute('open')}><FileText size={15} />View original note</Link><button onClick={() => { menu.current?.removeAttribute('open'); toggle() }}>{complete ? 'Reopen action' : 'Mark complete'}</button><button className="danger-text" onClick={() => choose('delete')}><Trash2 size={15} />Delete action</button></div>
      </details>
    </div>
    {!dialog && <ErrorNotice error={error} />}
    {dialog === 'edit' && <Dialog title="Edit action" onClose={() => { if (!busy) setDialog(undefined) }}>
      <form className="form-stack" onSubmit={event => { event.preventDefault(); void change('PATCH', values, 'Action updated') }}>
        <TaskFields value={values} onChange={setValues} projects={projects} existing={task.projectId} />
        <p className="muted">The original note and AI evidence stay linked to this action.</p><ErrorNotice error={error} />
        <div className="form-actions"><button className="button" type="button" onClick={() => setDialog(undefined)} disabled={busy}>Cancel</button><button className="button primary" disabled={busy || !values.title.trim()}>{busy ? 'Saving…' : 'Save changes'}</button></div>
      </form>
    </Dialog>}
    {dialog === 'delete' && <Confirm title="Delete action?" text={`“${task.title}” will be removed. The original note will remain.`} action="Delete action" danger busy={busy} error={error} onClose={() => setDialog(undefined)} onConfirm={() => void change('DELETE', undefined, 'Action deleted')} />}
  </li>
}
