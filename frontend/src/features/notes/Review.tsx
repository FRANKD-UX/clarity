import { CalendarDays, Check, FileText, Pencil, Sparkles, UserRound } from 'lucide-react'
import { useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useWorkspace } from '../../app/context'
import { BackLink, Confirm, Dialog, Empty, ErrorNotice, PageIntro, ProjectChip } from '../../components/ui'
import { api, messageOf, notePath, segment, type Analysis, type Candidate, type NoteDetail, type TaskFields as Fields } from '../../lib/api'
import { formatDate } from '../../lib/format'
import { useUnsaved } from '../../lib/hooks'
import { TaskFields } from '../tasks/TaskFields'
import { PriorityLabel, taskFields } from '../tasks/TaskList'

export function Review({ note, analysis }: { note: NoteDetail; analysis: Analysis }) {
  const { projects, changed } = useWorkspace()
  const navigate = useNavigate()
  const bypass = useRef(false)
  const [summary, setSummary] = useState(analysis.summary)
  const [candidates, setCandidates] = useState(analysis.candidates)
  const [editing, setEditing] = useState<Candidate>()
  const [values, setValues] = useState<Fields>()
  const [discarding, setDiscarding] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string>()
  const selected = candidates.filter(candidate => candidate.selected)
  const dirty = summary !== analysis.summary || JSON.stringify(candidates) !== JSON.stringify(analysis.candidates)
  const blocker = useUnsaved(dirty, bypass)

  async function save(discard = false) {
    if (busy) return
    setError(undefined); setBusy(true)
    try {
      const updated = await api<NoteDetail>(`/notes/${segment(note.id)}/${discard ? 'discard-analysis' : 'confirm'}`, 'POST', discard
        ? { revision: note.revision }
        : { revision: note.revision, summary, keyPoints: analysis.keyPoints, selectedActions: selected.map(action => ({ candidateId: action.id, ...taskFields(action) })) })
      bypass.current = true
      changed(discard ? 'Analysis discarded; note kept as a draft' : `Saved ${updated.taskCount} ${updated.taskCount === 1 ? 'action' : 'actions'}`)
      void navigate(notePath(updated), { replace: true })
    } catch (e) { setError(messageOf(e)) } finally { setBusy(false) }
  }

  return <div className="review-wrap">
    <BackLink to="/inbox">Back to Inbox</BackLink>
    <PageIntro title="AI Review" eyebrow="Review before saving" description={note.title || 'Untitled note'} action={<Link className="button" to={`/notes/${segment(note.id)}?edit=1`}><Pencil size={15} />Edit original</Link>} />
    <p className="callout">Check the summary and source quotes. Only selected actions will be saved.</p>
    {analysis.warnings.map(warning => <p className="callout warning" role="status" key={warning}>{warning}</p>)}
    <div className="review-grid">
      <div className="review-editorial">
        <section className="surface review-panel"><h2><Sparkles size={17} />Summary</h2>
          <label className="sr-only" htmlFor="review-summary">Reviewed summary</label><textarea id="review-summary" rows={5} value={summary} onChange={event => setSummary(event.target.value)} maxLength={1200} disabled={busy} />
          {!!analysis.keyPoints.length && <><h3>Key points</h3><ul className="key-points">{analysis.keyPoints.map((point, index) => <li key={index}><Check size={15} />{point}</li>)}</ul></>}
        </section>
        <details className="surface review-panel source-panel" open><summary><FileText size={17} />Original note</summary><p className="muted">Captured for {formatDate(note.referenceDate)}{note.author && ` · ${note.author}`}</p><div className="source-text">{note.body}</div></details>
      </div>
      <section className="review-actions"><div className="section-head"><h2>Extracted actions</h2><span className="muted">{selected.length} selected</span></div>
        {candidates.length ? <ul className="candidate-list">{candidates.map(candidate => {
          const original = analysis.candidates.find(item => item.id === candidate.id)!
          const edits = Object.keys(taskFields(candidate)).filter(key => candidate[key as keyof Fields] !== original[key as keyof Fields])
          return <li key={candidate.id} className="candidate">
            <div className="candidate-head"><input type="checkbox" checked={candidate.selected} disabled={busy} aria-label={`Include ${candidate.title}`} onChange={event => setCandidates(list => list.map(item => item.id === candidate.id ? { ...item, selected: event.target.checked } : item))} />
              <div><h3>{candidate.title}</h3><div className="candidate-meta"><span><UserRound size={14} />{candidate.owner ?? 'Unassigned'}</span><span><CalendarDays size={14} />{candidate.dueDate ? formatDate(candidate.dueDate) : 'No date'}</span><PriorityLabel priority={candidate.priority} /><ProjectChip project={projects.find(project => project.id === candidate.projectId)} /></div></div>
              <button className="icon-button" title="Edit candidate" aria-label={`Edit ${candidate.title}`} disabled={busy} onClick={() => { setEditing(candidate); setValues(taskFields(candidate)) }}><Pencil size={16} /></button></div>
            <div className="candidate-evidence"><div className="candidate-tags"><span className={`kind ${candidate.kind}`}>{candidate.kind === 'explicit' ? 'Explicit' : 'Suggestion'}</span>{!!edits.length && <span className="kind edited">Edited in review: {edits.map(field => field === 'dueDate' ? 'due date' : field === 'projectId' ? 'project' : field).join(', ')}</span>}</div>
              <blockquote>{candidate.sourceQuote}</blockquote>
              {candidate.dueText && <small className="muted">Deadline cue: “{candidate.dueText}”</small>}
              {!!candidate.flags.length && <ul className="flags">{candidate.flags.map(flag => <li key={flag}>{flag}</li>)}</ul>}
            </div>
          </li>
        })}</ul> : <Empty title="No actions found">The note can still be saved with its reviewed summary.</Empty>}
      </section>
    </div>
    {!discarding && <ErrorNotice error={error} />}
    <div className="review-footer"><p className="muted">{selected.length ? `${selected.length} ${selected.length === 1 ? 'action' : 'actions'} will be added to All Actions.` : 'No actions selected. Only the note and summary will be saved.'}</p><div className="form-actions"><button className="button" disabled={busy} onClick={() => { setError(undefined); setDiscarding(true) }}>Discard analysis</button><button className="button primary" disabled={busy || !summary.trim()} onClick={() => void save()}><Check size={18} />{busy ? 'Saving…' : selected.length ? 'Save to Tasks' : 'Save note'}</button></div></div>
    {editing && values && <Dialog title="Edit candidate" onClose={() => setEditing(undefined)}><form className="form-stack" onSubmit={event => { event.preventDefault(); setCandidates(list => list.map(candidate => candidate.id === editing.id ? { ...candidate, ...values } : candidate)); setEditing(undefined) }}>
      <TaskFields value={values} onChange={setValues} projects={projects} existing={analysis.candidates.find(item => item.id === editing.id)?.projectId ?? null} />
      <blockquote>{editing.sourceQuote}</blockquote>
      <div className="form-actions"><button type="button" className="button" onClick={() => setEditing(undefined)}>Cancel</button><button className="button primary" disabled={!values.title.trim()}>Apply edits</button></div>
    </form></Dialog>}
    {discarding && <Confirm title="Discard this analysis?" text="The original note will stay in Inbox as a draft. The AI result and review edits will be removed." action="Discard analysis" busy={busy} error={error} onClose={() => setDiscarding(false)} onConfirm={() => void save(true)} />}
    {blocker.state === 'blocked' && <Confirm title="Leave this review?" text="Unsaved edits and selections will be lost. The stored analysis will still be available in Inbox." action="Leave review" danger onClose={() => blocker.reset()} onConfirm={() => blocker.proceed()} />}
  </div>
}
