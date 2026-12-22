import { AlertCircle, ArrowLeft, FileText, LoaderCircle, X } from 'lucide-react'
import { useEffect, useId, useRef, type ReactNode, type SelectHTMLAttributes } from 'react'
import { Link } from 'react-router-dom'
import { priorities, type Project } from '../lib/api'
import { words } from '../lib/format'

export function Dialog({ title, onClose, children, className = '' }: { title: string; onClose: () => void; children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  useEffect(() => {
    const dialog = ref.current
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null
    dialog?.showModal()
    const preferred = dialog?.querySelector<HTMLElement>('[data-autofocus]')
    preferred?.focus()
    return () => { dialog?.close(); if (opener?.isConnected) opener.focus() }
  }, [])
  return <dialog ref={ref} aria-labelledby={titleId} className={`dialog ${className}`}
    onCancel={event => { event.preventDefault(); onClose() }}
    onClick={event => { if (event.target === event.currentTarget) onClose() }}>
    <div className="dialog-inner">
      <div className="section-head"><h2 id={titleId}>{title}</h2><button className="icon-button" onClick={onClose} title="Close" aria-label="Close"><X size={19} /></button></div>
      {children}
    </div>
  </dialog>
}

export function Confirm({ title, text, action, onClose, onConfirm, busy, danger = false, error }: {
  title: string; text: string; action: string; onClose: () => void; onConfirm: () => void; busy?: boolean; danger?: boolean; error?: string;
}) {
  return <Dialog title={title} onClose={() => { if (!busy) onClose() }}>
    <p>{text}</p><ErrorNotice error={error} />
    <div className="form-actions">
      <button className="button" onClick={onClose} disabled={busy} data-autofocus>Cancel</button>
      <button className={`button ${danger ? 'danger-button' : 'primary'}`} onClick={onConfirm} disabled={busy}>{busy ? 'Working…' : action}</button>
    </div>
  </Dialog>
}

export function ErrorNotice({ error, retry }: { error?: string; retry?: () => void }) {
  if (!error) return null
  return <div className="error" role="alert"><AlertCircle size={18} /><div>{error}</div>{retry && <button className="button" onClick={retry}>Retry</button>}</div>
}

export function Loading({ text = 'Loading workspace…' }: { text?: string }) {
  return <p className="loading" role="status"><LoaderCircle className="spinner" size={17} />{text}</p>
}

export function Empty({ title, children, action }: { title: string; children: ReactNode; action?: ReactNode }) {
  return <div className="empty"><FileText size={21} aria-hidden="true" /><h3>{title}</h3><p>{children}</p>{action}</div>
}

export function PageIntro({ title, description, eyebrow, action }: { title: string; description: string; eyebrow?: string; action?: ReactNode }) {
  return <header className="page-intro"><div>{eyebrow && <p className="eyebrow">{eyebrow}</p>}<h1>{title}</h1><p>{description}</p></div>{action}</header>
}

export function BackLink({ to, children }: { to: string; children: ReactNode }) {
  return <Link className="back-link" to={to}><ArrowLeft size={15} />{children}</Link>
}

export function ProjectChip({ project }: { project?: Project }) {
  return project ? <span className="project-chip" data-colour={project.colour}>{project.name}{project.archived ? ' · Archived' : ''}</span> : null
}

export function ProjectSelect({ projects, existing, includeArchived = false, ...props }: SelectHTMLAttributes<HTMLSelectElement> & { projects: Project[]; existing?: string | null; includeArchived?: boolean }) {
  return <select {...props}><option value="">{includeArchived ? 'All projects' : 'No project'}</option>{includeArchived && <option value="none">No project</option>}
    {projects.filter(project => includeArchived || !project.archived || project.id === existing).map(project => (
      <option key={project.id} value={project.id}>{project.name}{project.archived ? ' (archived)' : ''}</option>
    ))}</select>
}

export function PrioritySelect(props: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select {...props}>{priorities.map(priority => <option key={priority} value={priority}>{words(priority)}</option>)}</select>
}
