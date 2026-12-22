export type Theme = 'system' | 'light' | 'dark'
export type Priority = 'high' | 'medium' | 'low'
export type Colour = 'sage' | 'ochre' | 'clay' | 'lilac' | 'slate' | 'rose'
export const colours: Colour[] = ['sage', 'ochre', 'clay', 'lilac', 'slate', 'rose']
export const priorities: Priority[] = ['high', 'medium', 'low']
export type State = 'draft' | 'review' | 'processed' | 'archived'

export interface Settings { displayName: string; theme: Theme; timezone: string }
export interface Health { storage: 'ok'; aiConfigured: boolean; provider: string }
export interface Project { id: string; name: string; colour: Colour; archived: boolean; noteCount: number; taskCount: number }
interface Record { id: string; createdAt: string; updatedAt: string }
export interface Note extends Record {
  title: string; author: string | null; projectId: string | null; referenceDate: string; revision: number;
  state: State; taskCount: number;
}
export interface Draft { title: string; body: string; author: string; referenceDate: string; projectId: string | null }
export interface TaskFields { title: string; owner: string | null; dueDate: string | null; priority: Priority; projectId: string | null }
export interface Candidate extends TaskFields {
  id: string; kind: 'explicit' | 'suggested'; sourceQuote: string; dueText: string | null; flags: string[];
  selected: boolean; evidence: { owner: string | null; deadline: string | null; priority: string | null };
}
export interface Task extends Record, TaskFields {
  noteId: string; noteTitle: string; status: 'open' | 'completed'; sourceQuote: string;
  completedAt: string | null; original: Candidate; editedFields: string[]; candidateId: string;
}
export interface Analysis { summary: string; keyPoints: string[]; candidates: Candidate[]; warnings: string[]; promptVersion: string; model: string }
export interface NoteDetail extends Note {
  body: string; timezone: string; summary: string | null; keyPoints: string[] | null; analysis: Analysis | null;
  tasks: Task[]; processedAt: string | null; archivedAt: string | null;
}
export interface Dashboard {
  asOf: string; open: number; dueToday: number; overdue: number; completed: number; focus: Task[]; recent: Note[];
}
export interface SearchResults { notes: Note[]; projects: Project[]; tasks: Task[] }

export class ApiError extends Error {
  constructor(message: string, readonly code: string, readonly retryable: boolean) { super(message) }
}

export async function api<T>(path: string, method = 'GET', payload?: unknown, signal?: AbortSignal): Promise<T> {
  const writesJson = method !== 'GET' && method !== 'DELETE'
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method, signal,
      headers: writesJson ? { 'Content-Type': 'application/json' } : undefined,
      body: writesJson ? JSON.stringify(payload ?? {}) : undefined,
    })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new ApiError('Clarity cannot reach the local server. Check that it is running, then retry.', 'OFFLINE', true)
  }
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => null)
  if (data === null || !response.ok) {
    throw new ApiError(data?.error?.message ?? 'The server did not return a usable response. Try again.', data?.error?.code ?? 'BAD_RESPONSE', data?.error?.retryable ?? true)
  }
  return data as T
}

export const messageOf = (error: unknown) => error instanceof Error ? error.message : 'Something went wrong. Try again.'
export const segment = encodeURIComponent
export const notePath = (note: Note) => `/notes/${segment(note.id)}${note.state === 'review' ? '/review' : ''}`
