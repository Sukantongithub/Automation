import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard, ListTodo, Rss,
  Inbox, Bell, Settings, Zap,
} from 'lucide-react'

const navItems = [
  { to: '/dashboard',     icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/tasks',         icon: ListTodo,         label: 'My Tasks' },
  { to: '/rss',           icon: Rss,              label: 'RSS Feeds' },
  { to: '/results',       icon: Inbox,            label: 'Results' },
  { to: '/notifications', icon: Bell,             label: 'Notifications' },
  { to: '/settings',      icon: Settings,         label: 'Settings' },
]

export default function Sidebar() {
  return (
    <aside className="w-60 flex-shrink-0 bg-gray-900 border-r border-gray-800 flex flex-col">
      {/* Logo */}
      <div className="flex items-center gap-3 px-5 py-5 border-b border-gray-800">
        <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
          <Zap size={16} className="text-white" />
        </div>
        <div>
          <p className="text-sm font-bold text-gray-100 leading-tight">AI Tasks</p>
          <p className="text-xs text-gray-500">Automation Platform</p>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 ${
                isActive
                  ? 'bg-brand-600 text-white'
                  : 'text-gray-400 hover:bg-gray-800 hover:text-gray-100'
              }`
            }
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      <div className="px-5 py-4 border-t border-gray-800">
        <p className="text-xs text-gray-600">Powered by Qwen3-4B</p>
        <p className="text-xs text-gray-700">Running on Kaggle GPU</p>
      </div>
    </aside>
  )
}
