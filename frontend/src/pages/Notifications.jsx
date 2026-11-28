import { useState } from 'react'
import Button from '../components/ui/Button'
import { Send, Bot } from 'lucide-react'
import toast from 'react-hot-toast'

export default function Notifications() {
  const [form, setForm] = useState({
    bot_token: '',
    chat_id: '',
  })
  const [saved, setSaved] = useState(false)

  function handleSave(e) {
    e.preventDefault()
    if (!form.bot_token || !form.chat_id) {
      return toast.error('Both fields are required')
    }
    // Store in localStorage (actual values go in backend .env)
    localStorage.setItem('tg_configured', '1')
    setSaved(true)
    toast.success('Telegram config saved! Add these to your backend .env file.')
  }

  return (
    <div className="max-w-lg space-y-6">
      <div className="card space-y-5">
        <div className="flex items-center gap-3 mb-2">
          <div className="w-9 h-9 rounded-lg bg-blue-500/20 flex items-center justify-center">
            <Bot size={18} className="text-blue-400" />
          </div>
          <div>
            <p className="text-sm font-semibold text-gray-100">Telegram Notifications</p>
            <p className="text-xs text-gray-500">Get notified when tasks complete or fail</p>
          </div>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="label">Bot Token</label>
            <input
              className="input font-mono text-sm"
              placeholder="1234567890:ABCdef..."
              value={form.bot_token}
              onChange={e => setForm(f => ({ ...f, bot_token: e.target.value }))}
            />
            <p className="text-xs text-gray-600 mt-1">
              Get from <a href="https://t.me/BotFather" target="_blank" rel="noreferrer"
                className="text-brand-400 hover:underline">@BotFather</a> on Telegram
            </p>
          </div>

          <div>
            <label className="label">Your Chat ID</label>
            <input
              className="input font-mono text-sm"
              placeholder="123456789"
              value={form.chat_id}
              onChange={e => setForm(f => ({ ...f, chat_id: e.target.value }))}
            />
            <p className="text-xs text-gray-600 mt-1">
              Get from <a href="https://t.me/userinfobot" target="_blank" rel="noreferrer"
                className="text-brand-400 hover:underline">@userinfobot</a> on Telegram
            </p>
          </div>

          <Button type="submit" icon={Send} className="w-full">
            Save Configuration
          </Button>
        </form>

        {saved && (
          <div className="bg-emerald-500/10 border border-emerald-500/20 rounded-lg p-4 text-sm text-emerald-400">
            <p className="font-medium mb-1">Next step:</p>
            <p className="text-xs text-emerald-300">
              Add these values to your backend <code className="bg-gray-800 px-1 rounded">.env</code> file:
            </p>
            <pre className="text-xs text-emerald-300 mt-2 font-mono">
{`TELEGRAM_BOT_TOKEN=${form.bot_token}
TELEGRAM_CHAT_ID=${form.chat_id}`}
            </pre>
          </div>
        )}
      </div>

      {/* Setup guide */}
      <div className="card space-y-3">
        <p className="text-sm font-medium text-gray-300">How to set up Telegram Bot</p>
        <ol className="text-xs text-gray-500 space-y-2 list-decimal list-inside">
          <li>Open Telegram and search for <strong className="text-gray-400">@BotFather</strong></li>
          <li>Send <code className="bg-gray-800 px-1 rounded">/newbot</code> and follow the prompts</li>
          <li>Copy the bot token and paste it above</li>
          <li>Search for <strong className="text-gray-400">@userinfobot</strong> and send any message</li>
          <li>Copy your chat ID and paste it above</li>
          <li>Start a conversation with your bot (send it any message)</li>
          <li>Add both values to your backend <code className="bg-gray-800 px-1 rounded">.env</code> file</li>
        </ol>
      </div>
    </div>
  )
}
