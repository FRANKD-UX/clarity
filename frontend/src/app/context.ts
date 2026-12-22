import { useOutletContext } from 'react-router-dom'
import type { Project, Settings } from '../lib/api'

export interface Workspace {
  settings: Settings
  projects: Project[]
  version: number
  today: string
  changed: (message?: string) => void
  updateSettings: (settings: Settings) => void
  newProject: () => void
}

export const useWorkspace = () => useOutletContext<Workspace>()
