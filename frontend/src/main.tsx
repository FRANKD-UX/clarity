import { createRoot } from 'react-dom/client'
import { useEffect, useState } from 'react'
import { createBrowserRouter, Link, RouterProvider } from 'react-router-dom'
import '@fontsource-variable/manrope/index.css'
import '@fontsource/instrument-serif/latin-400.css'
import './styles/app.css'
import { Shell } from './app/Shell'
import { Capture } from './features/notes/Capture'
import { Actions } from './routes/Actions'
import { Inbox, NoteRoute } from './routes/Notes'
import { ProjectRoute, Projects } from './routes/Projects'
import { Settings } from './routes/Settings'
import { Today } from './routes/Today'
import { Empty, ErrorNotice, Loading } from './components/ui'
import { DemoContext, type DemoStatus } from './app/demo'
import { api, messageOf } from './lib/api'

const router = createBrowserRouter([{ element: <Shell />, children: [
  { index: true, element: <Today /> },
  { path: 'inbox', element: <Inbox /> },
  { path: 'notes/new', element: <Capture /> },
  { path: 'notes/:id', element: <NoteRoute /> },
  { path: 'notes/:id/review', element: <NoteRoute review /> },
  { path: 'actions', element: <Actions /> },
  { path: 'projects', element: <Projects /> },
  { path: 'projects/:id', element: <ProjectRoute /> },
  { path: 'archive', element: <Inbox archive /> },
  { path: 'settings', element: <Settings /> },
  { path: '*', element: <Empty title="Page not found" action={<Link className="button" to="/">Back to Today</Link>}>This page may have moved.</Empty> },
] }])

function Start() {
  const [status, setStatus] = useState<DemoStatus>()
  const [error, setError] = useState<string>()
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    api<DemoStatus>('/demo/session', 'POST', {}, controller.signal).then(setStatus, err => {
      if (!controller.signal.aborted) setError(messageOf(err))
    })
    return () => controller.abort()
  }, [attempt])
  if (!status) return <main className="content" style={{ paddingTop: 24 }}>
    {error ? <ErrorNotice error={error} retry={() => { setError(undefined); setAttempt(n => n + 1) }} /> : <Loading text="Opening Clarity…" />}
  </main>
  return <DemoContext.Provider value={status}><RouterProvider router={router} /></DemoContext.Provider>
}

createRoot(document.getElementById('root')!).render(<Start />)
