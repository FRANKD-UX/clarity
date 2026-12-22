import { Archive, ArrowRight, Folder, Pencil, Plus, RotateCcw } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { useWorkspace } from '../app/context'
import { BackLink, Confirm, Empty, ErrorNotice, Loading, PageIntro } from '../components/ui'
import { NoteList } from '../features/notes/NoteList'
import { ProjectForm } from '../features/projects/ProjectForm'
import { TaskList } from '../features/tasks/TaskList'
import { api, messageOf, segment, type Note, type Project, type Task } from '../lib/api'
import { useResource } from '../lib/hooks'

export function Projects() {
  const { projects, newProject } = useWorkspace()
  const [params, setParams] = useSearchParams()
  const archived = params.get('view') === 'archived'
  const shown = projects.filter(project => project.archived === archived)
  return <>
    <PageIntro title="Projects" eyebrow="Organise" description="Give related notes and actions a place of their own." action={<button className="button primary" onClick={newProject}><Plus size={17} />New project</button>} />
    <div className="tabs" aria-label="Project status"><button className="button" aria-pressed={!archived} onClick={() => setParams({})}>Active</button><button className="button" aria-pressed={archived} onClick={() => setParams({ view: 'archived' })}>Archived</button></div>
    {shown.length ? <ul className="project-list">{shown.map(project => <li key={project.id}>
      <Link to={`/projects/${segment(project.id)}`} data-colour={project.colour}><span className="project-icon"><Folder size={22} /></span><span><strong>{project.name}</strong><small>{project.noteCount} {project.noteCount === 1 ? 'note' : 'notes'} · {project.taskCount} {project.taskCount === 1 ? 'action' : 'actions'}</small></span><ArrowRight size={17} /></Link>
    </li>)}</ul> : <Empty title={archived ? 'No archived projects' : 'No projects yet'}>{archived ? 'Archived projects keep their linked notes and actions.' : 'Add a project to group work across notes.'}</Empty>}
  </>
}

export function ProjectRoute() {
  const { id = '' } = useParams()
  const { version, changed } = useWorkspace()
  const path = `/projects/${segment(id)}`
  const result = useResource<Project>(path, version, true)
  const tasks = useResource<Task[]>(`/tasks?project=${segment(id)}`, version, true)
  const notes = useResource<Note[]>(`/notes?projectId=${segment(id)}`, version, true)
  const [dialog, setDialog] = useState<'edit' | 'archive'>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string>()
  const project = result.data

  async function changeArchive() {
    if (!project || busy) return
    setBusy(true); setError(undefined)
    try { await api(`${path}/${project.archived ? 'restore' : 'archive'}`, 'POST'); changed(project.archived ? 'Project restored' : 'Project archived'); setDialog(undefined) }
    catch (e) { setError(messageOf(e)) } finally { setBusy(false) }
  }

  if (result.error) return <><BackLink to="/projects">Back to Projects</BackLink><ErrorNotice retry={result.retry} error={result.error} /></>
  if (!project) return <Loading text="Opening project…" />
  return <>
    <BackLink to={project.archived ? '/projects?view=archived' : '/projects'}>Back to Projects</BackLink>
    <PageIntro title={project.name} eyebrow={project.archived ? 'Archived project' : 'Project'} description={`${project.noteCount} ${project.noteCount === 1 ? 'note' : 'notes'} · ${project.taskCount} ${project.taskCount === 1 ? 'action' : 'actions'}`} action={<div className="button-group"><button className="button" onClick={() => setDialog('edit')}><Pencil size={16} />Edit project</button><button className="button" onClick={() => { setError(undefined); setDialog('archive') }}>{project.archived ? <RotateCcw size={16} /> : <Archive size={16} />}{project.archived ? 'Restore project' : 'Archive project'}</button></div>} />
    <div className="project-sections">
      <section><div className="section-head"><h2>Actions</h2><Link className="inline-link" to={`/actions?status=all&project=${segment(id)}`}>Filter all actions <ArrowRight size={15} /></Link></div>
        <ErrorNotice error={tasks.error} retry={tasks.retry} />{!tasks.data && !tasks.error && <Loading />}{tasks.data && (tasks.data.length ? <TaskList tasks={tasks.data} /> : <Empty title="No project actions">Assign an action to this project in review or All Actions.</Empty>)}</section>
      <section><div className="section-head"><h2>Notes</h2>{!project.archived && <Link className="inline-link" to={`/notes/new?project=${segment(id)}`}><Plus size={16} />New project note</Link>}</div>
        <ErrorNotice error={notes.error} retry={notes.retry} />{!notes.data && !notes.error && <Loading />}{notes.data && (notes.data.length ? <NoteList notes={notes.data} /> : <Empty title="No project notes">Notes assigned to this project appear here.</Empty>)}</section>
    </div>
    {dialog === 'edit' && <ProjectForm project={project} onClose={() => setDialog(undefined)} onSaved={() => { setDialog(undefined); changed('Project updated') }} />}
    {dialog === 'archive' && <Confirm title={project.archived ? 'Restore this project?' : 'Archive this project?'} text={project.archived ? 'You can assign notes and actions to this project again.' : 'Existing notes and actions stay linked. This project will be hidden from new assignments.'} action={project.archived ? 'Restore project' : 'Archive project'} busy={busy} error={error} onClose={() => setDialog(undefined)} onConfirm={() => void changeArchive()} />}
  </>
}
