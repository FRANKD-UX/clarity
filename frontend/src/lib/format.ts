const short = new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeZone: 'UTC' })
const long = new Intl.DateTimeFormat('en-GB', { dateStyle: 'full', timeZone: 'UTC' })

export function formatDate(value: string, full = false) {
  return (full ? long : short).format(new Date(`${value}T12:00:00Z`))
}

export function workspaceDate(zone: string, date = new Date()) {
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(date)
  const part = (type: string) => parts.find(item => item.type === type)?.value
  return `${part('year')}-${part('month')}-${part('day')}`
}

export function greeting(zone: string, date = new Date()) {
  const hour = Number(new Intl.DateTimeFormat('en-GB', { hour: '2-digit', hourCycle: 'h23', timeZone: zone }).format(date))
  return hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening'
}

export function dueLabel(due: string | null, today: string) {
  if (!due) return 'No date'
  if (due < today) return `Overdue · ${formatDate(due)}`
  if (due === today) return 'Today'
  const tomorrow = new Date(`${today}T12:00:00Z`)
  tomorrow.setUTCDate(tomorrow.getUTCDate() + 1)
  return due === tomorrow.toISOString().slice(0, 10) ? 'Tomorrow' : formatDate(due)
}

export function noteTime(value: string, zone: string, today: string) {
  const date = new Date(value)
  return workspaceDate(zone, date) === today
    ? new Intl.DateTimeFormat('en-GB', { timeStyle: 'short', timeZone: zone }).format(date)
    : formatDate(workspaceDate(zone, date))
}

export const words = (value: string) => value.charAt(0).toUpperCase() + value.slice(1)
