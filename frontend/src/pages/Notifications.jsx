import { useState } from 'react'
import { useQuery, useMutation } from 'react-query'
import { notificationsApi } from '../api/client'
import Button from '../components/ui/Button'
import { Send, Bot, CheckCircle2, AlertCircle } from 'lucide-react'
import toast from 'react-hot-toast'

export default function Notifications() {
  const [form, setForm] = useState({
    bot_token: '',
    chat_id: '',
  })
  const [saved, setSaved] = useState(false)

  const { data: tgStatus } = useQuery(
    'notification-status',
    () => notificationsApi.status().then(r => r.data),
    { refetchInterval: 30_000 }
  )

  const testMutation = useMutation(
    () => notificationsApi.test().then(r => r.data),
    {
      onSuccess: () => toast.success('Test Telegram message sent! Check your Telegram.'),
      onError: (err) => toast.error(err?.response?.data?.detail || 'Failed to send test message'),
    }
  )

  function handleSave(e) {
    e.preventDefault()
    if (!form.bot_token || !form.chat_id) {
      return toast.error('Both fields are required')
    }
    setSaved(true)
    toast.success('Copy the snippet below into your backend .env file.')
  }

  return (
    <div className="max-w-lg space-y-6">
      {/* Live backend status */}
      <div className="card flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          {tgStatus?.telegram_configured ? (
            <CheckCircle2 size={20} className="text-emerald-400 flex-shrink-0" />
          ) : (
            <AlertCircle size={20} className="text-yellow-400 flex-shrink-0" />
          )}
          <div>
            <p className="text-sm font-medium text-gray-200">
              {tgStatus?.telegram_configured
                ? 'Telegram Bot Connected'
                : 'Telegram Bot Not Configured'}
            </p>
            <p className="text-xs text-gray-500">
              {tgStatus?.telegram_configured
                ? 'Backend .env has TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID set.'
                : 'Add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to backend/.env'}
            </p>
          </div>
        </div>
        <Button
          size="sm"
          variant="secondary"
          icon={Send}
          loading={testMutation.isLoading}
          disabled={!tgStatus?.telegram_configured}
          onClick={() => testMutation.mutate()}
        >
          Send Test
        </Button>
      </div>

      {/* Config generator */}
      <div className="card space-y-5">
        <div className="flex items-center gap-3 mb-2">
          <div className="w-9 h-9 rounded-lg bg-blue-500/20 flex items-center justify-center">
            <Bot size={18} className="text-blue-400" />
          </div>
          <div>
            <p className="text-sm font-semibold text-gray-100">Telegram Bot Setup</p>
            <p className="text-xs text-gray-500">
              Notifies on task started, completed, failed, timed out, or needs approval
            </p>
          </div>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="label">Bot Token</label>
            <input
              type="password"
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
            Generate .env Snippet
          </Button>
        </form>

        {saved && (
          <div className="bg-emerald-500/10 border border-emerald-500/20 rounded-lg p-4 text-sm text-emerald-400">
            <p className="font-medium mb-1">Next step:</p>
            <p className="text-xs text-emerald-300">
              Add these values to your backend <code className="bg-gray-800 px-1 rounded">.env</code> file and restart uvicorn:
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
          <li>Start a conversation with your bot (send <code className="bg-gray-800 px-1 rounded">/start</code>)</li>
          <li>Add both values to <code className="bg-gray-800 px-1 rounded">backend/.env</code>, restart backend, and click <strong>Send Test</strong></li>
        </ol>
      </div>
    </div>
  )
}
