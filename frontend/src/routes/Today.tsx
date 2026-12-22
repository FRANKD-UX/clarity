import { ArrowRight, CalendarDays, CircleCheck, ClipboardCheck, FilePenLine, Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useWorkspace } from '../app/context'
import { useDemo } from '../app/demo'
import { Empty, ErrorNotice, Loading } from '../components/ui'
import { NoteList } from '../features/notes/NoteList'
import { TaskList } from '../features/tasks/TaskList'
import type { Dashboard } from '../lib/api'
import { formatDate, greeting } from '../lib/format'
import { useResource } from '../lib/hooks'

export function Today() {
  const { settings, today, version } = useWorkspace()
  const { demo } = useDemo()
  const { data, error, retry } = useResource<Dashboard>(`/dashboard?day=${today}`, version, true)
  return <div className="today-page">
    <header className="today-header"><p className="today-date">{formatDate(data?.asOf ?? today, true)}</p><h1>{greeting(settings.timezone)}, {settings.displayName}.</h1><p>Turn your thoughts into clear actions.</p></header>
    <ErrorNotice error={error} retry={retry} />
    <div className="today-grid">
      <div className="today-primary">
        {!data && !error && <Loading text="Loading today’s plan…" />}
        {data && <>
          <div className="metrics" aria-label="Workspace totals">
            <Link className="metric" to="/actions?status=open"><span><ClipboardCheck size={21} />Open actions</span><strong>{data.open}</strong><small>{data.overdue ? `${data.overdue} overdue` : 'Across your workspace'}</small></Link>
            <Link className="metric metric-date" to="/actions?status=open&due=today"><span><CalendarDays size={21} />Due today</span><strong>{data.dueToday}</strong><small>{data.dueToday ? 'Ready to focus on' : 'No deadlines today'}</small></Link>
            <Link className="metric" to="/actions?status=completed"><span><CircleCheck size={21} />Completed</span><strong>{data.completed}</strong><small>Actions marked done</small></Link>
          </div>
          <section className="focus-section"><div className="section-head"><h2>Your focus today</h2><Link className="inline-link" to="/actions">View all actions <ArrowRight size={16} /></Link></div>
            {data.focus.length ? <TaskList tasks={data.focus} compact /> : <Empty title="A clear slate">Review a note to bring its actions into your focus list.</Empty>}
          </section>
        </>}
      </div>
      <aside className="today-rail">
        <section className="capture-card"><h2><Sparkles size={20} />Capture a new note</h2><p>{demo ? <>Open one of the three synthetic notes in your <Link className="inline-link" to="/inbox">Inbox</Link>, or try a sample of your own.</> : 'Paste your notes, meeting summary or a voice transcript, and let AI organise it for you.'}</p>
          <div className="capture-links"><Link className="button primary" to="/notes/new?focus=body"><Sparkles size={17} />Process with AI</Link><Link className="button" to="/notes/new"><FilePenLine size={17} />Write a note</Link></div>
        </section>
        <section className="recent-section"><div className="section-head"><h2>Recent notes</h2><Link className="inline-link" to="/inbox?tab=all">View all <ArrowRight size={16} /></Link></div>
          {data && (data.recent.length ? <NoteList notes={data.recent} compact /> : <Empty title="No notes yet" action={<Link className="inline-link" to="/notes/new?sample=1">Try a sample note <ArrowRight size={15} /></Link>}>Keep ideas and commitments together.</Empty>)}
        </section>
      </aside>
    </div>
  </div>
}
