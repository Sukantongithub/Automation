import { useState } from 'react'
import Badge from '../ui/Badge'
import Button from '../ui/Button'
import TaskDetail from './TaskDetail'
import { scheduleLabel, fromNow } from '../../utils/dateUtils'
import { Pause, Play, Trash2, Clock, Calendar, Eye, Zap } from 'lucide-react'
import { usePauseTask, useResumeTask, useDeleteTask, useRunTaskNow } from '../../hooks/useTasks'

export default function TaskCard({ task }) {
  const [showDetail, setShowDetail] = useState(false)
  const pause  = usePauseTask()
  const resume = useResumeTask()
  const del    = useDeleteTask()
  const runNow = useRunTaskNow()

  const isPaused    = task.status === 'paused'
  const isScheduled = task.status === 'scheduled'
  const isActive    = task.status === 'running' || task.status === 'queued'

  return (
    <>
      <div className="card hover:border-gray-700 transition-colors duration-200">
        <div className="flex items-start justify-between gap-3">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1.5">
              <Badge status={task.status} />
              <span className="text-xs text-gray-500 uppercase tracking-wide font-medium">
                {task.task_type?.replace(/_/g, ' ')}
              </span>
            </div>
            <h3 className="text-sm font-semibold text-gray-100 truncate">{task.task_name}</h3>
            <p className="text-xs text-gray-500 mt-1 line-clamp-2 italic">
              "{task.instruction}"
            </p>
          </div>
        </div>

        <div className="mt-4 flex items-center gap-4 text-xs text-gray-500">
          <span className="flex items-center gap-1.5">
            <Calendar size={12} />
            {scheduleLabel(task.schedule)}
          </span>
          {task.next_run_at && (
            <span className="flex items-center gap-1.5">
              <Clock size={12} />
              Next: {fromNow(task.next_run_at)}
            </span>
          )}
        </div>

        <div className="mt-4 flex items-center gap-2 border-t border-gray-800 pt-4 flex-wrap">
          <Button
            size="sm" variant="ghost" icon={Eye}
            onClick={() => setShowDetail(true)}
          >
            Details
          </Button>

          {!isActive && (
            <Button
              size="sm" variant="primary" icon={Zap}
              loading={runNow.isLoading}
              onClick={() => runNow.mutate(task.id)}
            >
              Run Now
            </Button>
          )}

          {(isScheduled || isPaused) && (
            isPaused ? (
              <Button
                size="sm" variant="secondary" icon={Play}
                loading={resume.isLoading}
                onClick={() => resume.mutate(task.id)}
              >
                Resume
              </Button>
            ) : (
              <Button
                size="sm" variant="secondary" icon={Pause}
                loading={pause.isLoading}
                onClick={() => pause.mutate(task.id)}
              >
                Pause
              </Button>
            )
          )}

          <Button
            size="sm" variant="danger" icon={Trash2}
            loading={del.isLoading}
            onClick={() => {
              if (confirm(`Delete "${task.task_name}"?`)) del.mutate(task.id)
            }}
          >
            Delete
          </Button>

          {task.last_run_at && (
            <span className="ml-auto text-xs text-gray-600">
              Last run {fromNow(task.last_run_at)}
            </span>
          )}
        </div>
      </div>

      <TaskDetail
        task={task}
        isOpen={showDetail}
        onClose={() => setShowDetail(false)}
      />
    </>
  )
}
