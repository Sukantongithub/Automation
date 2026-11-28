import { useState } from 'react'
import { useParseInstruction, useCreateTask } from '../../hooks/useTasks'
import Button from '../ui/Button'
import { Sparkles, AlertCircle, CheckCircle2 } from 'lucide-react'
import toast from 'react-hot-toast'

const TASK_TYPES = [
  { value: 'search_jobs',            label: 'Search Jobs' },
  { value: 'search_and_summarize',   label: 'Search & Summarize' },
  { value: 'generate_content',       label: 'Generate Content' },
  { value: 'generate_recommendation',label: 'Generate Recommendation' },
  { value: 'generate_report',        label: 'Generate Report' },
  { value: 'fetch_rss',              label: 'Fetch RSS Feed' },
  { value: 'process_dataset',        label: 'Process Dataset' },
  { value: 'run_notebook',           label: 'Run Notebook' },
]

const FREQUENCIES = [
  { value: 'daily',   label: 'Daily' },
  { value: 'weekly',  label: 'Weekly' },
  { value: 'monthly', label: 'Monthly' },
  { value: 'once',    label: 'Once' },
]

const DAYS = ['monday','tuesday','wednesday','thursday','friday','saturday','sunday']

const TIMEZONES = [
  'Asia/Kolkata', 'UTC', 'America/New_York',
  'America/Los_Angeles', 'Europe/London', 'Asia/Singapore',
]

export default function TaskForm({ onSuccess }) {
  const [step, setStep]               = useState('input')   // input | preview | confirm
  const [instruction, setInstruction] = useState('')
  const [parsed, setParsed]           = useState(null)
  const [form, setForm]               = useState(null)

  const parseMutation  = useParseInstruction()
  const createMutation = useCreateTask()

  // STEP 1 — Parse instruction
  async function handleParse() {
    if (!instruction.trim()) return toast.error('Please enter an instruction')
    try {
      const result = await parseMutation.mutateAsync(instruction)
      setParsed(result)
      setForm({
        instruction,
        task_name:   result.task_name,
        task_type:   result.suggested_task_type || 'generate_content',
        schedule: {
          frequency:    result.schedule.frequency,
          time:         result.schedule.time,
          timezone:     result.schedule.timezone,
          day_of_week:  result.schedule.day_of_week || '',
          day_of_month: result.schedule.day_of_month || 1,
        },
        parameters:            result.parameters || {},
        notification_channel:  'telegram',
        timeout_seconds:       3600,
      })
      setStep('preview')
    } catch {
      toast.error('Failed to parse instruction. Please try again.')
    }
  }

  // STEP 2 — Confirm and create
  async function handleCreate() {
    try {
      await createMutation.mutateAsync(form)
      setStep('input')
      setInstruction('')
      setParsed(null)
      setForm(null)
      onSuccess?.()
    } catch { /* handled by hook */ }
  }

  function setScheduleField(key, value) {
    setForm(f => ({ ...f, schedule: { ...f.schedule, [key]: value } }))
  }

  // ── STEP 1: Input ───────────────────────────────────────────
  if (step === 'input') {
    return (
      <div className="space-y-4">
        <div>
          <label className="label">Describe your task in plain English</label>
          <textarea
            className="input resize-none h-28"
            placeholder={`Examples:\n• Every day at 8 AM, search for fresher Java jobs in Chennai\n• Pick 3 books for me each month based on sci-fi\n• Send me AI industry news every Friday evening`}
            value={instruction}
            onChange={e => setInstruction(e.target.value)}
          />
        </div>
        <Button
          onClick={handleParse}
          loading={parseMutation.isLoading}
          icon={Sparkles}
          className="w-full"
          size="lg"
        >
          Understand & Preview Task
        </Button>
      </div>
    )
  }

  // ── STEP 2: Preview & Edit ───────────────────────────────────
  if (step === 'preview' && form) {
    return (
      <div className="space-y-5">
        {/* Warnings */}
        {parsed?.warnings?.length > 0 && (
          <div className="flex gap-3 p-3 bg-yellow-500/10 border border-yellow-500/20 rounded-lg">
            <AlertCircle size={16} className="text-yellow-400 flex-shrink-0 mt-0.5" />
            <div className="text-sm text-yellow-300 space-y-1">
              {parsed.warnings.map((w, i) => <p key={i}>{w}</p>)}
            </div>
          </div>
        )}

        {/* Original instruction (read-only) */}
        <div className="p-3 bg-gray-800 rounded-lg">
          <p className="text-xs text-gray-500 mb-1">Your instruction</p>
          <p className="text-sm text-gray-300 italic">"{instruction}"</p>
        </div>

        <div className="grid grid-cols-2 gap-4">
          {/* Task Name */}
          <div className="col-span-2">
            <label className="label">Task Name</label>
            <input
              className="input"
              value={form.task_name}
              onChange={e => setForm(f => ({ ...f, task_name: e.target.value }))}
            />
          </div>

          {/* Task Type */}
          <div>
            <label className="label">Task Type</label>
            <select className="select" value={form.task_type}
              onChange={e => setForm(f => ({ ...f, task_type: e.target.value }))}>
              {TASK_TYPES.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
            </select>
          </div>

          {/* Frequency */}
          <div>
            <label className="label">Frequency</label>
            <select className="select" value={form.schedule.frequency}
              onChange={e => setScheduleField('frequency', e.target.value)}>
              {FREQUENCIES.map(f => <option key={f.value} value={f.value}>{f.label}</option>)}
            </select>
          </div>

          {/* Time */}
          <div>
            <label className="label">Time</label>
            <input type="time" className="input" value={form.schedule.time}
              onChange={e => setScheduleField('time', e.target.value)} />
          </div>

          {/* Timezone */}
          <div>
            <label className="label">Timezone</label>
            <select className="select" value={form.schedule.timezone}
              onChange={e => setScheduleField('timezone', e.target.value)}>
              {TIMEZONES.map(tz => <option key={tz} value={tz}>{tz}</option>)}
            </select>
          </div>

          {/* Day of week (weekly only) */}
          {form.schedule.frequency === 'weekly' && (
            <div>
              <label className="label">Day of Week</label>
              <select className="select" value={form.schedule.day_of_week}
                onChange={e => setScheduleField('day_of_week', e.target.value)}>
                <option value="">— select day —</option>
                {DAYS.map(d => <option key={d} value={d}>{d.charAt(0).toUpperCase() + d.slice(1)}</option>)}
              </select>
            </div>
          )}

          {/* Day of month (monthly only) */}
          {form.schedule.frequency === 'monthly' && (
            <div>
              <label className="label">Day of Month</label>
              <input type="number" min={1} max={28} className="input"
                value={form.schedule.day_of_month}
                onChange={e => setScheduleField('day_of_month', parseInt(e.target.value))} />
            </div>
          )}

          {/* Timeout */}
          <div>
            <label className="label">Max Runtime (seconds)</label>
            <input type="number" className="input" value={form.timeout_seconds}
              onChange={e => setForm(f => ({ ...f, timeout_seconds: parseInt(e.target.value) }))} />
          </div>
        </div>

        <div className="flex gap-3 pt-2">
          <Button variant="secondary" onClick={() => setStep('input')} className="flex-1">
            ← Edit Instruction
          </Button>
          <Button
            onClick={handleCreate}
            loading={createMutation.isLoading}
            icon={CheckCircle2}
            className="flex-1"
          >
            Confirm & Schedule
          </Button>
        </div>
      </div>
    )
  }

  return null
}
