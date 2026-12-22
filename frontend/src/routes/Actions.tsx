import { Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useWorkspace } from '../app/context'
import { Empty, ErrorNotice, Loading, PageIntro, ProjectSelect } from '../components/ui'
import { TaskList } from '../features/tasks/TaskList'
import { priorities, type Task } from '../lib/api'
import { words } from '../lib/format'
import { useResource } from '../lib/hooks'

export function Actions() {
  const { projects, version, today } = useWorkspace()
  const [params, setParams] = useSearchParams()
  const status = params.get('status') ?? 'open'
  const value = (key: string) => params.get(key) ?? ''
  const query = value('q')
  const [q, setQ] = useState(query)
  useEffect(() => { setQ(query) }, [query])
  const task = value('task')
  const apiParams = new URLSearchParams(params)
  apiParams.delete('task')
  apiParams.set('day', today)
  if (status === 'all') apiParams.delete('status')
  else apiParams.set('status', status)
  const result = useResource<Task[]>(`/tasks?${apiParams}`, version, true)
  const owners = useResource<Task[]>('/tasks', version, true)
  const ownerChoices = [...new Set((owners.data ?? []).flatMap(item => item.owner ? [item.owner] : []).concat(value('owner') && value('owner') !== 'none' ? [value('owner')] : []))].sort((a, b) => a.localeCompare(b))

  function filter(key: string, v: string) {
    const next = new URLSearchParams(params)
    next.delete('task')
    if (v) next.set(key, v); else next.delete(key)
    setParams(next)
  }

  return <>
    <PageIntro title="All Actions" eyebrow="Organise" description="Every confirmed action, across all your notes." />
    <div className="actions-top"><div className="tabs" aria-label="Action status">{['all', 'open', 'completed'].map(item => <button className="button" aria-pressed={status === item} key={item} onClick={() => filter('status', item)}>{words(item)}</button>)}</div>
      <form className="inline-search" onSubmit={event => { event.preventDefault(); filter('q', q.trim()) }}><label className="sr-only" htmlFor="action-search">Search actions</label><input id="action-search" placeholder="Search actions…" value={q} maxLength={200} onChange={event => setQ(event.target.value)} /><button className="button" title="Search actions" aria-label="Apply action search"><Search size={17} /></button></form></div>
    <div className="filter-bar">
      <label>Project<ProjectSelect aria-label="Project" projects={projects} value={value('project')} onChange={event => filter('project', event.target.value)} includeArchived /></label>
      <label>Priority<select aria-label="Priority" value={value('priority')} onChange={event => filter('priority', event.target.value)}><option value="">Any priority</option>{priorities.map(priority => <option key={priority} value={priority}>{words(priority)}</option>)}</select></label>
      <label>Due<select aria-label="Due" value={value('due')} onChange={event => filter('due', event.target.value)}><option value="">Any date</option><option value="overdue">Overdue</option><option value="today">Today</option><option value="upcoming">Upcoming</option><option value="none">No date</option></select></label>
      <label>Owner<select aria-label="Owner" value={value('owner')} onChange={event => filter('owner', event.target.value)}><option value="">Any owner</option><option value="none">Unassigned</option>{ownerChoices.map(owner => <option key={owner}>{owner}</option>)}</select></label>
      <label>Sort by<select aria-label="Sort by" value={value('sort') || 'due'} onChange={event => filter('sort', event.target.value)}><option value="due">Due date</option><option value="priority">Priority</option><option value="newest">Newest</option></select></label>
      <button className="button" onClick={() => { setQ(''); setParams({}) }}>Clear filters</button>
    </div>
    <ErrorNotice error={result.error} retry={result.retry} />
    {!result.data && !result.error && <Loading text="Loading actions…" />}
    {result.data && <><p role="status" className="result-count">{result.data.length} {result.data.length === 1 ? 'action' : 'actions'}</p>
      {result.data.length ? <TaskList tasks={result.data} highlight={task} /> : <Empty title="No matching actions">Try clearing the filters or process a new note and save its actions.</Empty>}</>}
  </>
}
