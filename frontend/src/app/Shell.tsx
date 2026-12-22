import { Archive, Folder, House, Inbox, List, Menu, Plus, Search as SearchIcon, Settings as SettingsIcon } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { Dialog, ErrorNotice, Loading } from '../components/ui'
import { ProjectForm } from '../features/projects/ProjectForm'
import { Search } from '../features/search/Search'
import { segment, type Note, type Project, type Settings } from '../lib/api'
import { workspaceDate } from '../lib/format'
import { useResource } from '../lib/hooks'
import type { Workspace } from './context'

const navigation = [
  { to: '/', label: 'Today', icon: House }, { to: '/inbox', label: 'Inbox', icon: Inbox },
  { to: '/actions', label: 'All Actions', icon: List }, { to: '/projects', label: 'Projects', icon: Folder },
  { to: '/archive', label: 'Archive', icon: Archive },
]

export function Shell() {
  const [version, setVersion] = useState(0)
  const [now, setNow] = useState(() => new Date())
  const [drawer, setDrawer] = useState(false)
  const [search, setSearch] = useState(false)
  const [projectForm, setProjectForm] = useState(false)
  const [status, setStatus] = useState('')
  const [override, setOverride] = useState<Settings>()
  const prefs = useResource<Settings>('/settings')
  const projects = useResource<Project[]>('/projects', version, true)
  const drafts = useResource<Note[]>('/notes?state=draft', version, true)
  const reviews = useResource<Note[]>('/notes?state=review', version, true)
  const settings = override ?? prefs.data
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const changed = useCallback((message?: string) => { setVersion(v => v + 1); if (message) setStatus(message) }, [])

  useEffect(() => {
    const refresh = () => setNow(new Date())
    const timer = window.setInterval(refresh, 20_000)
    document.addEventListener('visibilitychange', refresh)
    window.addEventListener('focus', refresh)
    return () => { clearInterval(timer); document.removeEventListener('visibilitychange', refresh); window.removeEventListener('focus', refresh) }
  }, [])
  useEffect(() => {
    if (!settings) return
    document.documentElement.dataset.theme = settings.theme
    try { localStorage.setItem('clarity-theme', settings.theme) } catch { /* server settings still apply */ }
  }, [settings])
  useEffect(() => {
    const keyboard = (event: KeyboardEvent) => {
      if (event.defaultPrevented || (event.target instanceof HTMLElement && (event.target.matches('textarea,[contenteditable]') || event.target.closest('dialog')))) return
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); setSearch(true) }
    }
    document.addEventListener('keydown', keyboard)
    return () => document.removeEventListener('keydown', keyboard)
  }, [])
  useEffect(() => {
    if (!status) return
    const timer = window.setTimeout(() => setStatus(''), 5000)
    return () => window.clearTimeout(timer)
  }, [status])

  const count = (drafts.data?.length ?? 0) + (reviews.data?.length ?? 0)
  const active = projects.data?.filter(project => !project.archived) ?? []
  const name = settings?.displayName ?? 'Frank'
  const context: Workspace | undefined = settings && {
    settings, projects: projects.data ?? [], version, today: workspaceDate(settings.timezone, now), changed,
    updateSettings: setOverride, newProject: () => setProjectForm(true),
  }

  function sidebar(close?: () => void) {
    return <>
      <Link to="/" onClick={close} className="brand"><span className="brand-mark" aria-hidden="true"><i /></span><span><strong>clarity.</strong><small>Make room for what matters.</small></span></Link>
      <Link to="/notes/new" onClick={close} className="button new-note"><Plus size={18} />New Note</Link>
      <nav aria-label="Main navigation">{navigation.map(({ to, label, icon: Icon }) => <NavLink end={to === '/'} key={to} to={to} onClick={close} className="nav-item"><Icon size={17} /><span>{label}</span>{to === '/inbox' && count > 0 && <small className="badge" aria-label={`${count} unprocessed notes`}>{count}</small>}</NavLink>)}</nav>
      <div className="side-projects"><div className="side-heading"><span>PROJECTS</span><button aria-label="Add project" title="Add project" className="icon-button" onClick={() => { close?.(); setProjectForm(true) }}><Plus size={17} /></button></div>
        <nav aria-label="Active projects">{active.map(project => <NavLink key={project.id} to={`/projects/${segment(project.id)}`} onClick={close} className="nav-item project-nav" data-colour={project.colour}><span className="dot" /><span>{project.name}</span></NavLink>)}</nav>
        {!active.length && <p className="side-hint">Organise related work with projects.</p>}
      </div>
      <Link to="/settings" onClick={close} className="profile"><span className="avatar" aria-hidden="true">{Array.from(name)[0]?.toUpperCase()}</span><span className="profile-name"><strong>{name}</strong><small>Personal workspace</small></span><SettingsIcon size={18} aria-label="Settings" /></Link>
    </>
  }

  return <div className="shell" data-page={pathname === '/' ? 'today' : undefined}>
    <a className="skip-link" href="#main">Skip to content</a>
    <aside className="sidebar desktop-sidebar">{sidebar()}</aside>
    <div className="main-shell">
      <div className="topbar"><button className="button mobile-menu" aria-label="Open navigation" onClick={() => setDrawer(true)}><Menu size={19} /></button><Link to="/" className="mobile-brand">clarity.</Link>
        <button className="search-trigger" onClick={() => setSearch(true)}><SearchIcon size={17} /><span>Search notes, actions or projects…</span><kbd>Ctrl K</kbd><span className="sr-only">Search workspace</span></button>
      </div>
      <main id="main" className="content" tabIndex={-1}>
        <ErrorNotice error={prefs.error} retry={prefs.retry} />
        <ErrorNotice error={projects.error} retry={projects.retry} />
        <ErrorNotice error={drafts.error || reviews.error} retry={() => { drafts.retry(); reviews.retry() }} />
        {context ? <Outlet context={context} /> : !prefs.error && <Loading />}
      </main>
    </div>
    {drawer && <Dialog title="Workspace navigation" onClose={() => setDrawer(false)} className="drawer">{sidebar(() => setDrawer(false))}</Dialog>}
    {search && <Search onClose={() => setSearch(false)} />}
    {projectForm && <ProjectForm onClose={() => setProjectForm(false)} onSaved={project => { setProjectForm(false); changed('Project created'); void navigate(`/projects/${segment(project.id)}`) }} />}
    <div className={status ? 'toast' : 'sr-only'} role="status" aria-live="polite">{status}</div>
  </div>
}
