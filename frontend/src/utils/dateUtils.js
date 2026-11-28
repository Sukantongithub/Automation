import { format, formatDistanceToNow, parseISO } from 'date-fns'

export function formatDate(dateStr) {
  if (!dateStr) return '—'
  try {
    return format(parseISO(dateStr), 'dd MMM yyyy, HH:mm')
  } catch {
    return dateStr
  }
}

export function fromNow(dateStr) {
  if (!dateStr) return '—'
  try {
    return formatDistanceToNow(parseISO(dateStr), { addSuffix: true })
  } catch {
    return dateStr
  }
}

export function scheduleLabel(schedule) {
  if (!schedule) return '—'
  const { frequency, time, day_of_week, day_of_month } = schedule
  if (frequency === 'daily')   return `Daily at ${time}`
  if (frequency === 'weekly')  return `Every ${day_of_week || 'week'} at ${time}`
  if (frequency === 'monthly') return `Monthly on ${day_of_month || 1} at ${time}`
  if (frequency === 'once')    return `Once at ${time}`
  return frequency
}
