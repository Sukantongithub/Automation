import { useTaskExecutionHistory } from '../../hooks/useExecutions'
import Badge from '../ui/Badge'
import { formatDate, fromNow } from '../../utils/dateUtils'
import { Clock, CheckCircle2, XCircle, AlertTriangle, ChevronDown, ChevronRight } from 'lucide-react'
import { useState } from 'react'

function StatusIcon({ status }) {
  if (status === 'completed') return <CheckCircle2 size={14} className="text-emerald-400" />
  if (status === 'failed')    return <XCircle       size={14} className="text-red-400" />
  if (status === 'timed_out') return <AlertTriangle size={14} className="text-orange-400" />
  return <Clock size={14} className="text-blue-400 animate-pulse" />
}

function ExecutionRow({ exec }) {
  const [expanded, setExpanded] = useState(false)
  const duration = exec.duration_seconds
    ? exec.duration_seconds < 60
      ? `${Math.round(exec.duration_seconds)}s`
      : `${Math.round(exec.duration_seconds / 60)}m ${Math.round(exec.duration_seconds % 60)}s`
    : null

  return (
    <div className="border border-gray-800 rounded-lg overflow-hidden">
      {/* Row header */}
      <button
        className="w-full flex items-center gap-3 px-4 py-3 hover:bg-gray-800/50 transition-colors text-left"
        onClick={() => setExpanded(e => !e)}
      >
        <StatusIcon status={exec.status} />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <Badge status={exec.status} />
            {duration && (
              <span className="text-xs text-gray-500 flex items-center gap-1">
                <Clock size={10} /> {duration}
              </span>
            )}
          </div>
          <p className="text-xs text-gray-500 mt-0.5">
            {exec.started_at ? formatDate(exec.started_at) : '—'}
            {exec.kaggle_notebook_id && (
              <span className="ml-2 text-gray-700 font-mono">
                nb: {exec.kaggle_notebook_id.slice(0, 12)}…
              </span>
            )}
          </p>
        </div>
        {expanded
          ? <ChevronDown size={14} className="text-gray-500 flex-shrink-0" />
          : <ChevronRight size={14} className="text-gray-500 flex-shrink-0" />
        }
      </button>

      {/* Expanded detail */}
      {expanded && (
        <div className="border-t border-gray-800 bg-gray-900/50 px-4 py-4 space-y-3">
          {/* Result */}
          {exec.result && (
            <div>
              <p className="text-xs font-medium text-gray-400 mb-1.5">Result</p>
              <pre className="bg-gray-800 rounded-lg p-3 text-xs text-gray-300 whitespace-pre-wrap break-words max-h-48 overflow-y-auto">
                {typeof exec.result === 'string'
                  ? exec.result
                  : JSON.stringify(exec.result, null, 2)}
              </pre>
            </div>
          )}

          {/* Error */}
          {exec.error_message && (
            <div>
              <p className="text-xs font-medium text-red-400 mb-1.5">Error</p>
              <pre className="bg-red-500/10 border border-red-500/20 rounded-lg p-3 text-xs text-red-300 whitespace-pre-wrap break-words">
                {exec.error_message}
              </pre>
            </div>
          )}

          {/* Logs */}
          {exec.logs?.length > 0 && (
            <div>
              <p className="text-xs font-medium text-gray-400 mb-1.5">Logs ({exec.logs.length})</p>
              <div className="bg-gray-950 rounded-lg p-3 max-h-40 overflow-y-auto font-mono">
                {exec.logs.map((log, i) => (
                  <p key={i} className="text-xs text-gray-400 leading-relaxed">{log}</p>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default function TaskHistory({ taskId }) {
  const { data: history, isLoading } = useTaskExecutionHistory(taskId)

  if (isLoading) {
    return <p className="text-sm text-gray-600 py-4 text-center">Loading history...</p>
  }

  if (!history?.length) {
    return (
      <p className="text-sm text-gray-600 py-4 text-center">
        No executions yet. This task will run when it becomes due.
      </p>
    )
  }

  return (
    <div className="space-y-2">
      <p className="text-xs text-gray-500 font-medium mb-3">
        {history.length} execution{history.length !== 1 ? 's' : ''} — newest first
      </p>
      {history.map(exec => (
        <ExecutionRow key={exec.id} exec={exec} />
      ))}
    </div>
  )
}
