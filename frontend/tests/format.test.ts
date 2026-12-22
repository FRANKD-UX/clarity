import { describe, expect, it } from 'vitest'
import { dueLabel, formatDate, greeting, workspaceDate } from '../src/lib/format'
import { notePath, type Note } from '../src/lib/api'

describe('workspace dates', () => {
  it('uses the configured timezone at a UTC day boundary', () => {
    const time = new Date('2026-12-21T22:05:00Z')
    expect(workspaceDate('Africa/Johannesburg', time)).toBe('2026-12-22')
    expect(workspaceDate('America/Los_Angeles', time)).toBe('2026-12-21')
    expect(greeting('Africa/Johannesburg', time)).toBe('Good morning')
    expect(greeting('America/Los_Angeles', time)).toBe('Good afternoon')
  })
  it('formats stored dates without timezone drift', () => {
    expect(dueLabel(null, '2026-12-22')).toBe('No date')
    expect(dueLabel('2026-12-22', '2026-12-22')).toBe('Today')
    expect(dueLabel('2027-01-01', '2026-12-31')).toBe('Tomorrow')
    expect(dueLabel('2026-12-21', '2026-12-22')).toBe('Overdue · 21 Dec 2026')
    expect(formatDate('2026-12-22', true)).toBe('Tuesday, 22 December 2026')
  })
})

it('routes each note state and encodes identifier segments', () => {
  const note = { id: 'note/1', state: 'review' } as Note
  expect(notePath(note)).toBe('/notes/note%2F1/review')
  expect(notePath({ ...note, state: 'archived' })).toBe('/notes/note%2F1')
})
