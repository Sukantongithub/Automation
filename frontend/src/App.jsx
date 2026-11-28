import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/layout/Layout'
import Dashboard from './pages/Dashboard'
import Tasks from './pages/Tasks'
import RssFeeds from './pages/RssFeeds'
import Results from './pages/Results'
import Notifications from './pages/Notifications'
import Settings from './pages/Settings'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard"      element={<Dashboard />} />
          <Route path="tasks"          element={<Tasks />} />
          <Route path="rss"            element={<RssFeeds />} />
          <Route path="results"        element={<Results />} />
          <Route path="notifications"  element={<Notifications />} />
          <Route path="settings"       element={<Settings />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
