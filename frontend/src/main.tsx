import { createRoot } from 'react-dom/client'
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
import { Empty } from './components/ui'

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

createRoot(document.getElementById('root')!).render(<RouterProvider router={router} />)
