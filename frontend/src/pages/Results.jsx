import { useExecutions, useExecutionStats } from '../hooks/useExecutions'
import Badge from '../components/ui/Badge'
import { formatDate, fromNow } from '../utils/dateUtils'
import { Inbox, Clock, CheckCircle2, XCircle, AlertTriangle, ChevronDown, ChevronRight } from 'lucide-react'
import { useState } from 'react'

const STATUS_FILTERS = [
  { label: 'All',       value: undefined },
  { label: 'Running',   value: 'running' },
  { label: 'Completed', value: 'completed' },
  { label: 'Failed',    value: 'failed' },
  { label: 'Timed Out', value: 'timed_out' },
]

function StatPill({ label, value, color }) {
  return (
    <div className={`flex items-center gap-2 px-3 py-2 rounded-lg bg-gray-900 border border-gray-800`}>
      <span className={`text-lg font-bold ${color}`}>{value ?? '—'}</span>
      <span className="text-xs text-gray-500">{label}</span>
    </div>
  )
}

function ExecutionRow({ exec }) {
  const [expanded, setExpanded] = useState(false)
  const duration = exec.duration_seconds
    ? exec.duration_seconds < 60
      ? `${Math.round(exec.duration_seconds)}s`
      : `${Math.round(exec.duration_seconds / 60)}m ${Math.round(exec.duration_seconds % 60)}s`
    : null

  return (
    <div className="border border-gray-800 rounded-xl overflow-hidden">
      <button
        className="w-full flex items-center gap-4 px-5 py-4 hover:bg-gray-800/40 transition-colors text-left"
        onClick={() => setExpanded(e => !e)}
      >
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <Badge status={exec.status} />
            <span className="text-sm font-medium text-gray-200 truncate">{exec.task_name}</span>
          </div>
          <div className="flex items-center gap-4 text-xs text-gray-500">
            <span>{formatDate(exec.started_at)}</span>
            {duration && (
              <span className="flex items-center gap-1">
                <Clock size={10} /> {duration}
              </span>
            )}
            {exec.kaggle_notebook_id && (
              <span className="font-mono text-gray-700">
                {exec.kaggle_notebook_id.slice(0, 16)}…
              </span>
            )}
          </div>
        </div>
        {expanded
          ? <ChevronDown size={14} className="text-gray-500 flex-shrink-0" />
          : <ChevronRight size={14} className="text-gray-500 flex-shrink-0" />
        }
      </button>

      {expanded && (
        <div className="border-t border-gray-800 bg-gray-900/50 px-5 py-4 space-y-4">
          {exec.result && (
            <div>
              <p className="text-xs font-semibold text-gray-400 mb-2">Result</p>
              <pre className="bg-gray-800 rounded-lg p-4 text-xs text-gray-300 whitespace-pre-wrap break-words max-h-64 overflow-y-auto">
                {typeof exec.result === 'string'
                  ? exec.result
                  : JSON.stringify(exec.result, null, 2)}
              </pre>
            </div>
          )}

          {exec.error_message && (
            <div>
              <p className="text-xs font-semibold text-red-400 mb-2">Error</p>
              <pre className="bg-red-500/10 border border-red-500/20 rounded-lg p-4 text-xs text-red-300 whitespace-pre-wrap">
                {exec.error_message}
              </pre>
            </div>
          )}

          {exec.logs?.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-gray-400 mb-2">
                Execution Logs ({exec.logs.length} lines)
              </p>
              <div className="bg-gray-950 rounded-lg p-4 max-h-48 overflow-y-auto font-mono">
                {exec.logs.map((log, i) => (
                  <p key={i} className="text-xs text-gray-400 leading-relaxed">{log}</p>
                ))}
              </div>
            </div>
          )}

          {!exec.result && !exec.error_message && !exec.logs?.length && (
            <p className="text-xs text-gray-600 text-center py-2">No result data yet.</p>
          )}
        </div>
      )}
    </div>
  )
}

export default function Results() {
  const [filter, setFilter] = useState(undefined)
  const { data: executions, isLoading } = useExecutions(filter)
  const { data: stats } = useExecutionStats()

  return (
    <div className="space-y-5">
      {/* Stats */}
      {stats && (
        <div className="flex flex-wrap gap-3">
          <StatPill label="Total Runs"  value={stats.total}     color="text-gray-200" />
          <StatPill label="Completed"   value={stats.completed} color="text-emerald-400" />
          <StatPill label="Failed"      value={stats.failed}    color="text-red-400" />
          <StatPill label="Running"     value={stats.running}   color="text-purple-400" />
          <StatPill label="Timed Out"   value={stats.timed_out} color="text-orange-400" />
          {stats.avg_duration_seconds && (
            <StatPill
              label="Avg Duration"
              value={`${Math.round(stats.avg_duration_seconds)}s`}
              color="text-blue-400"
            />
          )}
        </div>
      )}

      {/* Filters */}
      <div className="flex gap-2 flex-wrap">
        {STATUS_FILTERS.map(f => (
          <button
            key={String(f.value)}
            onClick={() => setFilter(f.value)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
              filter === f.value
                ? 'bg-brand-600 text-white'
                : 'bg-gray-800 text-gray-400 hover:bg-gray-700 hover:text-gray-200'
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      {/* Execution list */}
      {isLoading ? (
        <div className="text-center py-16 text-gray-600">Loading execution history...</div>
      ) : !executions?.length ? (
        <div className="card text-center py-20">
          <Inbox size={36} className="mx-auto text-gray-700 mb-3" />
          <p className="text-gray-500">No executions yet.</p>
          <p className="text-sm text-gray-600 mt-1">
            Executions appear here after tasks run on Kaggle.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {executions.map(exec => (
            <ExecutionRow key={exec.id} exec={exec} />
          ))}
        </div>
      )}
    </div>
  )
}
