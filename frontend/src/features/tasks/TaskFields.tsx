import { PrioritySelect, ProjectSelect } from '../../components/ui'
import type { Priority, Project, TaskFields as Fields } from '../../lib/api'

export function TaskFields({ value, onChange, projects, existing }: { value: Fields; onChange: (value: Fields) => void; projects: Project[]; existing: string | null }) {
  return <div className="field-grid">
    <label className="wide">Action title<input value={value.title} onChange={event => onChange({ ...value, title: event.target.value })} maxLength={200} required data-autofocus /></label>
    <label>Owner<input value={value.owner ?? ''} onChange={event => onChange({ ...value, owner: event.target.value || null })} maxLength={100} placeholder="Unassigned" /></label>
    <label>Due date<input type="date" value={value.dueDate ?? ''} onChange={event => onChange({ ...value, dueDate: event.target.value || null })} /></label>
    <label>Priority<PrioritySelect aria-label="Priority" value={value.priority} onChange={event => onChange({ ...value, priority: event.target.value as Priority })} /></label>
    <label>Project<ProjectSelect aria-label="Project" projects={projects} existing={existing} value={value.projectId ?? ''} onChange={event => onChange({ ...value, projectId: event.target.value || null })} /></label>
  </div>
}
