import { Bookmark, FileText, Sparkles } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import product from '../../../../samples/01-product-meeting.txt?raw'
import voice from '../../../../samples/02-voice-transcript.txt?raw'
import personal from '../../../../samples/03-personal-brain-dump.txt?raw'
import { useWorkspace } from '../../app/context'
import { useDemo } from '../../app/demo'
import { BackLink, Confirm, ErrorNotice, Loading, PageIntro, ProjectSelect } from '../../components/ui'
import { api, ApiError, messageOf, notePath, segment, type Draft, type Health, type NoteDetail } from '../../lib/api'
import { useResource, useUnsaved } from '../../lib/hooks'

const samples = [
  { title: 'Product sync — 22 Dec', body: product, author: '' },
  { title: 'Course outline voice note', body: voice, author: 'Frank' },
  { title: 'Personal brain dump', body: personal, author: '' },
]

export function Capture({ note }: { note?: NoteDetail }) {
  const { today, projects, changed } = useWorkspace()
  const { noteLimit, demo } = useDemo()
  const location = useLocation()
  const params = new URLSearchParams(location.search)
  const navigate = useNavigate()
  const afterSave = useRef(false)
  const title = useRef<HTMLInputElement>(null)
  const body = useRef<HTMLTextAreaElement>(null)
  const [baseline, setBaseline] = useState<Draft>(() => ({ title: note?.title ?? '', body: note?.body ?? '', author: note?.author ?? '', referenceDate: note?.referenceDate ?? today, projectId: note?.projectId ?? params.get('project') }))
  const [draft, setDraft] = useState<Draft>(() => !note && params.get('sample') === '1' ? { ...baseline, ...samples[0], referenceDate: '2026-12-22' } : baseline)
  const [record, setRecord] = useState(note)
  const [mode, setMode] = useState<'save' | 'process'>()
  const [error, setError] = useState<string | undefined>(location.state?.captureError)
  const [retry, setRetry] = useState<boolean>(location.state?.retry ?? false)
  const [confirmEdit, setConfirmEdit] = useState<'save' | 'process'>()
  const health = useResource<Health>('/health')
  const count = Array.from(draft.body).length
  const dirty = JSON.stringify(draft) !== JSON.stringify(baseline)
  const blocker = useUnsaved(dirty, afterSave)
  const focusBody = params.get('focus') === 'body' || params.has('sample')

  useEffect(() => { (focusBody ? body.current : title.current)?.focus() }, [focusBody])

  async function save(action: 'save' | 'process', allowed = false) {
    if (mode || count > noteLimit) return
    if (action === 'process' && !draft.body.trim()) { setError('Paste or write a note before processing.'); body.current?.focus(); return }
    if (!draft.referenceDate) { setError('Choose a reference date.'); return }
    if (record?.state === 'review' && dirty && !allowed) { setConfirmEdit(action); return }
    setConfirmEdit(undefined); setMode(action); setError(undefined); setRetry(false)
    let saved = record
    try {
      const payload = { ...draft, author: draft.author || null }
      saved = !record ? await api<NoteDetail>('/notes', 'POST', payload) : dirty
        ? await api<NoteDetail>(`/notes/${segment(record.id)}`, 'PATCH', { ...payload, revision: record.revision }) : record
      setRecord(saved); setBaseline(draft); changed(action === 'save' ? 'Draft saved' : undefined)
      if (action === 'process') {
        if (saved.state !== 'review') saved = await api<NoteDetail>(`/notes/${segment(saved.id)}/analyze`, 'POST', { revision: saved.revision })
        changed('Analysis ready for review')
      }
      afterSave.current = true
      void navigate(notePath(saved), { replace: true })
    } catch (e) {
      const retryable = e instanceof ApiError && e.retryable && action === 'process'
      if (saved && !note) { afterSave.current = true; void navigate(notePath(saved), { replace: true, state: { captureError: messageOf(e), retry: retryable } }) }
      setError(messageOf(e)); setRetry(retryable)
    } finally { setMode(undefined); if (note) afterSave.current = false }
  }

  function fill(index: string) {
    const sample = samples[Number(index) - 1]
    if (!sample) return
    const doFill = () => { setDraft(current => ({ ...current, ...sample, referenceDate: '2026-12-22' })); body.current?.focus() }
    if (draft.body.trim() && !samples.some(item => item.body === draft.body)) setReplaceSample({ run: doFill })
    else doFill()
  }
  const [replaceSample, setReplaceSample] = useState<{ run: () => void }>()

  return <div className="editor-wrap">
    <BackLink to={note?.state === 'review' ? `/notes/${segment(note.id)}/review` : '/inbox'}>{note?.state === 'review' ? 'Back to review' : 'Back to Inbox'}</BackLink>
    <PageIntro title={record ? 'Edit note' : 'New note'} eyebrow="Capture" description="A place for loose thoughts, meeting notes and transcripts." />
    <form className="editor surface" onSubmit={event => event.preventDefault()}>
      <fieldset disabled={!!mode} className="editor-fields">
        <label className="editor-title">Note title <span className="muted">· optional</span><input ref={title} value={draft.title} onChange={({ target: { value } }) => setDraft(current => ({ ...current, title: value }))} placeholder="Untitled note" maxLength={160} /></label>
        <div className="field-grid editor-meta">
          <label>Reference date<input type="date" value={draft.referenceDate} onChange={({ target: { value } }) => setDraft(current => ({ ...current, referenceDate: value }))} required /></label>
          <label>Project<ProjectSelect aria-label="Project" projects={projects} existing={note?.projectId} value={draft.projectId ?? ''} onChange={({ target: { value } }) => setDraft(current => ({ ...current, projectId: value || null }))} /></label>
          <label>Author <span className="muted">· optional</span><input value={draft.author} onChange={({ target: { value } }) => setDraft(current => ({ ...current, author: value }))} maxLength={100} placeholder="For “I” or “me”" /></label>
        </div>
        <div className="editor-toolbar"><label htmlFor="note-body"><FileText size={16} />Note text</label><label className="sample-control"><span className="sr-only">Load a synthetic sample</span><select value="" onChange={event => fill(event.target.value)}><option value="">Load a synthetic sample</option>{samples.map((sample, i) => <option key={sample.title} value={i + 1}>{sample.title}</option>)}</select></label></div>
        <textarea ref={body} id="note-body" value={draft.body} onChange={({ target: { value } }) => setDraft(current => ({ ...current, body: value }))} maxLength={noteLimit * 2} rows={10} placeholder="Paste or write your note here…" spellCheck aria-describedby="capture-privacy capture-count" aria-invalid={count > noteLimit} />
        <div className="editor-foot"><small id="capture-privacy">{demo && 'Use synthetic notes only. '}Only this note and its capture details are sent to Azure when you choose Process with AI.</small><small id="capture-count">{count.toLocaleString('en-GB')} / {noteLimit.toLocaleString('en-GB')}</small></div>
        <ErrorNotice error={count > noteLimit ? `Shorten this note to ${noteLimit.toLocaleString('en-GB')} characters before saving or processing.` : undefined} />
      </fieldset>
      {health.data?.aiConfigured === false && <p className="callout">{demo ? 'AI is unavailable in this demo. You can still save drafts.' : <>AI is not configured. You can still capture and save drafts. <Link to="/settings">View setup guidance</Link>.</>}</p>}
      <ErrorNotice error={error} retry={retry && !mode ? () => void save('process') : undefined} />
      {mode === 'process' && <Loading text="Reading your note…" />}
      <div className="form-actions"><button type="button" className="button" onClick={() => void save('save')} disabled={!!mode || count > noteLimit}><Bookmark size={16} />{mode === 'save' ? 'Saving…' : 'Save draft'}</button>
        <button className="button primary" type="button" onClick={() => void save('process')} disabled={!!mode || count > noteLimit || !draft.body.trim() || (demo && health.data?.aiConfigured === false)}><Sparkles size={17} />{mode === 'process' ? 'Processing…' : 'Process with AI'}</button></div>
    </form>
    {confirmEdit && <Confirm title="Replace this analysis?" text="Changing the original note discards the existing analysis. You can process the updated note again." action="Update original" onClose={() => setConfirmEdit(undefined)} onConfirm={() => void save(confirmEdit, true)} />}
    {replaceSample && <Confirm title="Replace this note text?" text="Loading the sample replaces the current editor text, title, author and reference date." action="Load sample" onClose={() => setReplaceSample(undefined)} onConfirm={() => { replaceSample.run(); setReplaceSample(undefined) }} />}
    {blocker.state === 'blocked' && <Confirm title="Leave without saving?" text="Unsaved changes to this note will be lost." action="Leave note" danger onClose={() => blocker.reset()} onConfirm={() => blocker.proceed()} />}
  </div>
}
