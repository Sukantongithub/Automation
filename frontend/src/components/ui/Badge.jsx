const statusConfig = {
  scheduled:      { label: 'Scheduled',      class: 'bg-blue-500/15 text-blue-400 border-blue-500/30' },
  queued:         { label: 'Queued',          class: 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30' },
  running:        { label: 'Running',         class: 'bg-purple-500/15 text-purple-400 border-purple-500/30' },
  completed:      { label: 'Completed',       class: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30' },
  failed:         { label: 'Failed',          class: 'bg-red-500/15 text-red-400 border-red-500/30' },
  timed_out:      { label: 'Timed Out',       class: 'bg-orange-500/15 text-orange-400 border-orange-500/30' },
  paused:         { label: 'Paused',          class: 'bg-gray-500/15 text-gray-400 border-gray-500/30' },
  needs_approval: { label: 'Needs Approval',  class: 'bg-pink-500/15 text-pink-400 border-pink-500/30' },
}

export default function Badge({ status }) {
  const config = statusConfig[status] || { label: status, class: 'bg-gray-500/15 text-gray-400' }
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${config.class}`}>
      {config.label}
    </span>
  )
}
