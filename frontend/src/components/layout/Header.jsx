import { useLocation } from 'react-router-dom'
import { CircleDot } from 'lucide-react'

const titles = {
  '/dashboard':     'Dashboard',
  '/tasks':         'My Tasks',
  '/rss':           'RSS Feeds',
  '/results':       'Results & Inbox',
  '/notifications': 'Notifications',
  '/settings':      'Settings',
}

export default function Header() {
  const { pathname } = useLocation()
  const title = titles[pathname] || 'AI Task Platform'

  return (
    <header className="h-14 flex items-center justify-between px-6 bg-gray-900 border-b border-gray-800 flex-shrink-0">
      <h1 className="text-base font-semibold text-gray-100">{title}</h1>
      <div className="flex items-center gap-2 text-xs text-emerald-400">
        <CircleDot size={12} className="animate-pulse" />
        <span>Backend connected</span>
      </div>
    </header>
  )
}
