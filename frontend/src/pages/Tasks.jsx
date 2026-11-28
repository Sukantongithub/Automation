import { useState } from 'react'
import { useTasks } from '../hooks/useTasks'
import TaskCard from '../components/tasks/TaskCard'
import TaskForm from '../components/tasks/TaskForm'
import Modal from '../components/ui/Modal'
import Button from '../components/ui/Button'
import { Plus, Search } from 'lucide-react'

const STATUS_FILTERS = [
  { label: 'All',       value: undefined },
  { label: 'Scheduled', value: 'scheduled' },
  { label: 'Running',   value: 'running' },
  { label: 'Completed', value: 'completed' },
  { label: 'Failed',    value: 'failed' },
  { label: 'Paused',    value: 'paused' },
]

export default function Tasks() {
  const [showCreate, setShowCreate] = useState(false)
  const [filter, setFilter]         = useState(undefined)
  const [search, setSearch]         = useState('')

  const { data: tasks, isLoading } = useTasks(filter)

  const filtered = (tasks || []).filter(t =>
    t.task_name.toLowerCase().includes(search.toLowerCase()) ||
    t.instruction.toLowerCase().includes(search.toLowerCase())
  )

  return (
    <div className="space-y-5">
      {/* Top bar */}
      <div className="flex items-center justify-between gap-4">
        <div className="relative flex-1 max-w-xs">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
          <input
            className="input pl-9 py-2 text-sm"
            placeholder="Search tasks..."
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
        </div>
        <Button icon={Plus} onClick={() => setShowCreate(true)}>
          New Task
        </Button>
      </div>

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

      {/* Task grid */}
      {isLoading ? (
        <div className="text-center py-16 text-gray-600">Loading tasks...</div>
      ) : filtered.length === 0 ? (
        <div className="card text-center py-16">
          <p className="text-gray-500 mb-4">No tasks yet.</p>
          <Button icon={Plus} onClick={() => setShowCreate(true)}>
            Create Your First Task
          </Button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filtered.map(task => <TaskCard key={task.id} task={task} />)}
        </div>
      )}

      {/* Create modal */}
      <Modal
        isOpen={showCreate}
        onClose={() => setShowCreate(false)}
        title="Create New Task"
        size="lg"
      >
        <TaskForm onSuccess={() => setShowCreate(false)} />
      </Modal>
    </div>
  )
}
