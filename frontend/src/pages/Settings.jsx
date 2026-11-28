import { useState } from 'react'
import Button from '../components/ui/Button'
import { Save } from 'lucide-react'
import toast from 'react-hot-toast'

const TIMEZONES = [
  'Asia/Kolkata', 'UTC', 'America/New_York',
  'America/Los_Angeles', 'Europe/London', 'Asia/Singapore',
  'Asia/Tokyo', 'Australia/Sydney',
]

export default function Settings() {
  const [form, setForm] = useState({
    timezone:        localStorage.getItem('timezone') || 'Asia/Kolkata',
    kaggle_username: '',
    kaggle_key:      '',
  })

  function handleSave(e) {
    e.preventDefault()
    localStorage.setItem('timezone', form.timezone)
    toast.success('Settings saved. Add Kaggle credentials to your backend .env file.')
  }

  return (
    <div className="max-w-lg space-y-6">
      <form onSubmit={handleSave} className="card space-y-5">
        <p className="text-sm font-semibold text-gray-200">General Settings</p>

        <div>
          <label className="label">Default Timezone</label>
          <select className="select" value={form.timezone}
            onChange={e => setForm(f => ({ ...f, timezone: e.target.value }))}>
            {TIMEZONES.map(tz => <option key={tz} value={tz}>{tz}</option>)}
          </select>
        </div>

        <Button type="submit" icon={Save} className="w-full">Save Settings</Button>
      </form>

      {/* Kaggle credentials info */}
      <div className="card space-y-3">
        <p className="text-sm font-medium text-gray-300">Kaggle API Credentials</p>
        <p className="text-xs text-gray-500">
          Kaggle credentials are stored securely in your backend environment
          and GitHub Actions secrets — never in the browser.
        </p>
        <div className="bg-gray-800 rounded-lg p-3 font-mono text-xs text-gray-400 space-y-1">
          <p>KAGGLE_USERNAME=your_username</p>
          <p>KAGGLE_KEY=your_api_key</p>
          <p>KAGGLE_KERNEL_SLUG=username/notebook</p>
        </div>
        <p className="text-xs text-gray-600">
          Get your API key from{' '}
          <a href="https://www.kaggle.com/settings/account" target="_blank" rel="noreferrer"
            className="text-brand-400 hover:underline">kaggle.com → Account → API</a>
        </p>
      </div>

      {/* MongoDB info */}
      <div className="card space-y-3">
        <p className="text-sm font-medium text-gray-300">Database</p>
        <div className="bg-gray-800 rounded-lg p-3 font-mono text-xs text-gray-400 space-y-1">
          <p># Local development</p>
          <p>MONGODB_URL=mongodb://localhost:27017</p>
          <p className="mt-1"># MongoDB Atlas (production)</p>
          <p>MONGODB_URL=mongodb+srv://user:pass@cluster.mongodb.net</p>
        </div>
      </div>
    </div>
  )
}
