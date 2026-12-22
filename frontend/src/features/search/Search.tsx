import { useState } from 'react'
import { FileText, Folder, ListChecks, Search as SearchIcon } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Dialog, ErrorNotice, Loading } from '../../components/ui'
import { notePath, segment, type SearchResults } from '../../lib/api'
import { words } from '../../lib/format'
import { useResource } from '../../lib/hooks'

export function Search({ onClose }: { onClose: () => void }) {
  const [text, setText] = useState('')
  const [query, setQuery] = useState('')
  const { data, error, retry } = useResource<SearchResults>(`/search?q=${segment(query)}`)
  const empty = data && !(data.notes.length || data.tasks.length || data.projects.length)
  return <Dialog title="Search workspace" onClose={onClose} className="search-dialog">
    <form className="search-form" onSubmit={event => { event.preventDefault(); setQuery(text.trim()) }}>
      <label className="sr-only" htmlFor="workspace-search">Search notes, actions or projects</label>
      <input id="workspace-search" data-autofocus value={text} maxLength={200} onChange={event => setText(event.target.value)} placeholder="Search notes, actions or projects…" />
      <button className="button primary"><SearchIcon size={16} />Search</button>
    </form>
    {!query && <p className="muted">Search titles, note text, summaries or task owners. Press Enter to search.</p>}
    {query && <><ErrorNotice error={error} retry={retry} />{!error && !data && <Loading text="Searching…" />}
      {empty && <p>No results for “{query}”. Try a different word.</p>}
      {!!data?.notes.length && <section className="search-group"><h3>Notes</h3>{data.notes.map(note => <Link to={notePath(note)} onClick={onClose} key={note.id}><FileText size={16} /> <span>{note.title || 'Untitled note'}</span><small>{words(note.state)}</small></Link>)}</section>}
      {!!data?.tasks.length && <section className="search-group"><h3>Actions</h3>{data.tasks.map(task => <Link to={`/actions?status=all&task=${segment(task.id)}`} onClick={onClose} key={task.id}><ListChecks size={16} /> <span>{task.title}</span><small>{words(task.status)}</small></Link>)}</section>}
      {!!data?.projects.length && <section className="search-group"><h3>Projects</h3>{data.projects.map(project => <Link to={`/projects/${segment(project.id)}`} onClick={onClose} key={project.id}><Folder size={16} /> <span>{project.name}</span>{project.archived && <small>Archived</small>}</Link>)}</section>}
    </>}
  </Dialog>
}
