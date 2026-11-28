import Modal from '../ui/Modal'
import Badge from '../ui/Badge'
import TaskHistory from './TaskHistory'
import { scheduleLabel, formatDate, fromNow } from '../../utils/dateUtils'
import { Calendar, Clock, Settings2, Hash } from 'lucide-react'

export default function TaskDetail({ task, isOpen, onClose }) {
  if (!task) return null

  const params = task.parameters || {}

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Task Details" size="xl">
      <div className="space-y-5">
        {/* Header */}
        <div className="flex items-start gap-3">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-1">
              <Badge status={task.status} />
              <span className="text-xs text-gray-500 uppercase tracking-wide">
                {task.task_type?.replace(/_/g, ' ')}
              </span>
            </div>
            <h2 className="text-base font-semibold text-gray-100">{task.task_name}</h2>
            <p className="text-sm text-gray-500 italic mt-1">"{task.instruction}"</p>
          </div>
        </div>

        {/* Meta grid */}
        <div className="grid grid-cols-2 gap-3">
          <div className="bg-gray-800 rounded-lg p-3">
            <div className="flex items-center gap-1.5 text-gray-500 mb-1">
              <Calendar size={12} />
              <span className="text-xs font-medium">Schedule</span>
            </div>
            <p className="text-sm text-gray-200">{scheduleLabel(task.schedule)}</p>
            <p className="text-xs text-gray-500 mt-0.5">{task.schedule?.timezone}</p>
          </div>

          <div className="bg-gray-800 rounded-lg p-3">
            <div className="flex items-center gap-1.5 text-gray-500 mb-1">
              <Clock size={12} />
              <span className="text-xs font-medium">Next Run</span>
            </div>
            <p className="text-sm text-gray-200">{fromNow(task.next_run_at)}</p>
            <p className="text-xs text-gray-500 mt-0.5">{formatDate(task.next_run_at)}</p>
          </div>

          <div className="bg-gray-800 rounded-lg p-3">
            <div className="flex items-center gap-1.5 text-gray-500 mb-1">
              <Clock size={12} />
              <span className="text-xs font-medium">Last Run</span>
            </div>
            <p className="text-sm text-gray-200">{fromNow(task.last_run_at)}</p>
            <p className="text-xs text-gray-500 mt-0.5">{formatDate(task.last_run_at)}</p>
          </div>

          <div className="bg-gray-800 rounded-lg p-3">
            <div className="flex items-center gap-1.5 text-gray-500 mb-1">
              <Settings2 size={12} />
              <span className="text-xs font-medium">Max Runtime</span>
            </div>
            <p className="text-sm text-gray-200">{task.timeout_seconds}s</p>
            <p className="text-xs text-gray-500 mt-0.5">
              {Math.round(task.timeout_seconds / 60)} minutes
            </p>
          </div>
        </div>

        {/* Parameters */}
        {Object.keys(params).length > 0 && (
          <div>
            <div className="flex items-center gap-1.5 text-gray-500 mb-2">
              <Hash size={12} />
              <span className="text-xs font-medium uppercase tracking-wide">Parameters</span>
            </div>
            <div className="bg-gray-800 rounded-lg p-3 grid grid-cols-2 gap-2">
              {Object.entries(params).map(([key, val]) => (
                key !== 'topic' && (
                  <div key={key}>
                    <p className="text-xs text-gray-500 capitalize">{key.replace(/_/g, ' ')}</p>
                    <p className="text-sm text-gray-200">{String(val)}</p>
                  </div>
                )
              ))}
            </div>
          </div>
        )}

        {/* Divider */}
        <div className="border-t border-gray-800 pt-4">
          <p className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-3">
            Execution History
          </p>
          <TaskHistory taskId={task.id} />
        </div>
      </div>
    </Modal>
  )
}
