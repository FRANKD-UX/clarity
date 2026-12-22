import { Archive, Check, Plus, RotateCcw } from 'lucide-react'
import { useState } from 'react'
import { Link, Navigate, useParams, useSearchParams } from 'react-router-dom'
import { useWorkspace } from '../app/context'
import { BackLink, Confirm, Empty, ErrorNotice, Loading, PageIntro, ProjectChip } from '../components/ui'
import { Capture } from '../features/notes/Capture'
import { NoteList } from '../features/notes/NoteList'
import { Review } from '../features/notes/Review'
import { TaskList } from '../features/tasks/TaskList'
import { api, messageOf, notePath, segment, type Note, type NoteDetail } from '../lib/api'
import { formatDate, noteTime, words } from '../lib/format'
import { useResource } from '../lib/hooks'

export function Inbox({ archive = false }: { archive?: boolean }) {
  const { version } = useWorkspace()
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') || 'inbox'
  const result = useResource<Note[]>(archive ? '/notes?state=archived' : '/notes', version, true)
  const notes = result.data?.filter(note => archive || (tab === 'all' ? note.state !== 'archived' : tab === 'processed' ? note.state === 'processed' : note.state === 'draft' || note.state === 'review'))
  return <>
    <PageIntro title={archive ? 'Archive' : 'Inbox'} eyebrow="Notes" description={archive ? 'Archived notes stay available as source evidence for your actions.' : 'Pick up a draft, review an analysis or revisit a saved note.'} action={!archive && <Link className="button primary" to="/notes/new"><Plus size={17} />New Note</Link>} />
    {!archive && <div className="tabs" aria-label="Note status">{[['inbox', 'To process'], ['processed', 'Processed'], ['all', 'All notes']].map(([value, label]) => <button className="button" key={value} aria-pressed={tab === value} onClick={() => setParams(value === 'inbox' ? {} : { tab: value })}>{label}</button>)}</div>}
    <ErrorNotice error={result.error} retry={result.retry} />
    {!notes && !result.error && <Loading />}
    {notes && (notes.length ? <NoteList notes={notes} allowDelete={!archive} /> : <Empty title={archive ? 'No archived notes' : tab === 'processed' ? 'No processed notes' : 'You’re all caught up'}>{archive ? 'Notes you archive will appear here.' : 'Start a new note or load one of the synthetic samples.'}</Empty>)}
  </>
}

export function NoteRoute({ review = false }: { review?: boolean }) {
  const { id = '' } = useParams()
  const [params] = useSearchParams()
  const { version } = useWorkspace()
  const result = useResource<NoteDetail>(`/notes/${segment(id)}`, version, true)
  if (result.error) return <><BackLink to="/inbox">Back to Inbox</BackLink><ErrorNotice error={result.error} retry={result.retry} /></>
  const note = result.data
  if (!note) return <Loading text="Opening note…" />
  if (review && note.state !== 'review') return <Navigate to={notePath(note)} replace />
  if (note.state === 'review' && !review && params.get('edit') !== '1') return <Navigate to={notePath(note)} replace />
  if (note.state === 'review' && review && note.analysis) return <Review key={`${id}:${note.revision}`} note={note} analysis={note.analysis} />
  if (note.state === 'draft' || note.state === 'review') return <Capture key={id} note={note} />
  return <NoteSource key={id} note={note} />
}

function NoteSource({ note }: { note: NoteDetail }) {
  const { changed, projects, settings, today } = useWorkspace()
  const [params] = useSearchParams()
  const [choosing, setChoosing] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string>()
  const archived = note.state === 'archived'
  const evidence = note.tasks.find(task => task.id === params.get('source'))

  async function toggleArchive() {
    if (busy) return
    setBusy(true); setError(undefined)
    try { await api(`/notes/${segment(note.id)}/${archived ? 'restore' : 'archive'}`, 'POST'); changed(archived ? 'Note restored' : 'Note archived'); setChoosing(false) }
    catch (e) { setError(messageOf(e)) } finally { setBusy(false) }
  }

  return <div className="review-wrap">
    <BackLink to={evidence ? '/actions?status=all' : archived ? '/archive' : '/inbox?tab=processed'}>{evidence ? 'All Actions' : archived ? 'Back to Archive' : 'Back to notes'}</BackLink>
    <PageIntro title={note.title || 'Untitled note'} eyebrow={archived ? 'Archived note' : 'Saved note'} description={`Reference date ${formatDate(note.referenceDate)} · Created ${noteTime(note.createdAt, settings.timezone, today)}${note.author ? ` · ${note.author}` : ''}`} action={<button className="button" onClick={() => { setError(undefined); setChoosing(true) }}>{archived ? <RotateCcw size={16} /> : <Archive size={16} />}{archived ? 'Restore note' : 'Archive note'}</button>} />
    <ProjectChip project={projects.find(project => project.id === note.projectId)} />
    {evidence && <section className="surface evidence-panel"><h2>Source evidence</h2><p><strong>{evidence.title}</strong></p><blockquote>{evidence.sourceQuote}</blockquote>
      {!!evidence.editedFields.length && <><p><strong>Human-edited fields</strong></p><dl className="evidence-edits">{evidence.editedFields.map(field => {
        const from = evidence.original[field as keyof typeof evidence.original]
        const to = evidence[field as keyof typeof evidence]
        const display = (value: unknown) => field === 'projectId' ? projects.find(project => project.id === value)?.name ?? 'No project' : typeof value === 'string' ? value : field === 'owner' ? 'Unassigned' : 'No date'
        return <div key={field}><dt>{field === 'dueDate' ? 'Due date' : field === 'projectId' ? 'Project' : words(field)}</dt><dd>Extracted: {display(from)} · Saved: {display(to)}</dd></div>
      })}</dl></>}
    </section>}
    <div className="detail-grid"><section className="surface review-panel"><h2>Reviewed summary</h2><p className="source-text">{note.summary}</p>
      {!!note.keyPoints?.length && <><h3>Key points</h3><ul className="key-points">{note.keyPoints.map((point, index) => <li key={index}><Check size={15} />{point}</li>)}</ul></>}
    </section><section className="surface review-panel"><h2>Original note</h2><div className="source-text">{note.body}</div></section></div>
    <section className="detail-actions"><div className="section-head"><h2>Linked actions</h2><span className="muted">{note.taskCount} {note.taskCount === 1 ? 'action' : 'actions'}</span></div>
      {note.tasks.length ? <TaskList tasks={note.tasks} highlight={evidence?.id} /> : <Empty title="No linked actions">The original note and reviewed summary are saved.</Empty>}</section>
    {choosing && <Confirm title={archived ? 'Restore this note?' : 'Archive this note?'} text={archived ? 'This note will return to the Processed list.' : 'The note will move to Archive. Its linked actions will stay in All Actions.'} action={archived ? 'Restore note' : 'Archive note'} error={error} busy={busy} onClose={() => setChoosing(false)} onConfirm={() => void toggleArchive()} />}
  </div>
}
