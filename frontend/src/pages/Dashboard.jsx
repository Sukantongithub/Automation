import { useTaskStats, useTasks } from '../hooks/useTasks'
import TaskCard from '../components/tasks/TaskCard'
import { CheckCircle2, Clock, Play, XCircle, ListTodo, PauseCircle } from 'lucide-react'

function StatCard({ label, value, icon: Icon, color }) {
  return (
    <div className="card flex items-center gap-4">
      <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${color}`}>
        <Icon size={20} />
      </div>
      <div>
        <p className="text-2xl font-bold text-gray-100">{value ?? '—'}</p>
        <p className="text-xs text-gray-500">{label}</p>
      </div>
    </div>
  )
}

export default function Dashboard() {
  const { data: stats } = useTaskStats()
  const { data: tasks } = useTasks()

  const upcoming = tasks
    ?.filter(t => t.status === 'scheduled' && t.next_run_at)
    .sort((a, b) => new Date(a.next_run_at) - new Date(b.next_run_at))
    .slice(0, 4) || []

  return (
    <div className="space-y-6">
      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <StatCard label="Total Tasks"  value={stats?.total}     icon={ListTodo}    color="bg-brand-500/20 text-brand-400" />
        <StatCard label="Scheduled"    value={stats?.scheduled} icon={Clock}       color="bg-blue-500/20 text-blue-400" />
        <StatCard label="Running"      value={stats?.running}   icon={Play}        color="bg-purple-500/20 text-purple-400" />
        <StatCard label="Completed"    value={stats?.completed} icon={CheckCircle2}color="bg-emerald-500/20 text-emerald-400" />
        <StatCard label="Failed"       value={stats?.failed}    icon={XCircle}     color="bg-red-500/20 text-red-400" />
        <StatCard label="Paused"       value={stats?.paused}    icon={PauseCircle} color="bg-gray-500/20 text-gray-400" />
      </div>

      {/* Upcoming Tasks */}
      <div>
        <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wide mb-3">
          Upcoming Tasks
        </h2>
        {upcoming.length === 0 ? (
          <div className="card text-center py-10 text-gray-600">
            No upcoming tasks. Create one from <strong className="text-gray-500">My Tasks</strong>.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {upcoming.map(task => <TaskCard key={task.id} task={task} />)}
          </div>
        )}
      </div>
    </div>
  )
}
