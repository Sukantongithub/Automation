import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import { rssApi } from '../api/client'
import Button from '../components/ui/Button'
import Modal from '../components/ui/Modal'
import { Plus, Trash2, Eye, Rss, ExternalLink } from 'lucide-react'
import { formatDate } from '../utils/dateUtils'
import toast from 'react-hot-toast'

function AddFeedForm({ onSuccess }) {
  const qc = useQueryClient()
  const [form, setForm] = useState({
    name: '', url: '', summary_frequency: 'daily',
    summary_time: '08:00', timezone: 'Asia/Kolkata',
  })
  const [preview, setPreview]     = useState(null)
  const [previewing, setPreviewing] = useState(false)

  const createMutation = useMutation(
    () => rssApi.create(form).then(r => r.data),
    {
      onSuccess: () => {
        qc.invalidateQueries('rss-feeds')
        toast.success('RSS feed added!')
        onSuccess?.()
      },
      onError: () => toast.error('Failed to add feed'),
    }
  )

  async function handlePreview() {
    if (!form.url) return toast.error('Enter a URL first')
    setPreviewing(true)
    try {
      const items = await rssApi.preview(form.url).then(r => r.data)
      setPreview(items)
      if (!form.name && items.length > 0) {
        setForm(f => ({ ...f, name: form.url }))
      }
    } catch {
      toast.error('Could not fetch feed. Check the URL.')
    } finally {
      setPreviewing(false)
    }
  }

  return (
    <div className="space-y-4">
      <div>
        <label className="label">Feed Name</label>
        <input className="input" placeholder="e.g. TechCrunch" value={form.name}
          onChange={e => setForm(f => ({ ...f, name: e.target.value }))} />
      </div>
      <div className="flex gap-2">
        <div className="flex-1">
          <label className="label">RSS Feed URL</label>
          <input className="input" placeholder="https://example.com/feed.xml" value={form.url}
            onChange={e => setForm(f => ({ ...f, url: e.target.value }))} />
        </div>
        <div className="flex items-end">
          <Button variant="secondary" icon={Eye} loading={previewing} onClick={handlePreview} size="md">
            Preview
          </Button>
        </div>
      </div>

      {/* Preview items */}
      {preview && (
        <div className="bg-gray-800 rounded-lg p-3 space-y-2 max-h-48 overflow-y-auto">
          <p className="text-xs text-gray-500 font-medium">Feed preview ({preview.length} items)</p>
          {preview.map((item, i) => (
            <div key={i} className="text-xs">
              <a href={item.link} target="_blank" rel="noreferrer"
                className="text-brand-400 hover:text-brand-300 flex items-center gap-1">
                {item.title} <ExternalLink size={10} />
              </a>
              {item.published && <p className="text-gray-600 mt-0.5">{item.published}</p>}
            </div>
          ))}
        </div>
      )}

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="label">Summary Frequency</label>
          <select className="select" value={form.summary_frequency}
            onChange={e => setForm(f => ({ ...f, summary_frequency: e.target.value }))}>
            <option value="daily">Daily</option>
            <option value="weekly">Weekly</option>
          </select>
        </div>
        <div>
          <label className="label">Time</label>
          <input type="time" className="input" value={form.summary_time}
            onChange={e => setForm(f => ({ ...f, summary_time: e.target.value }))} />
        </div>
      </div>

      <Button onClick={() => createMutation.mutate()} loading={createMutation.isLoading}
        className="w-full" size="lg">
        Add RSS Feed
      </Button>
    </div>
  )
}

export default function RssFeeds() {
  const [showAdd, setShowAdd] = useState(false)
  const qc = useQueryClient()

  const { data: feeds, isLoading } = useQuery(
    'rss-feeds',
    () => rssApi.list().then(r => r.data),
    { refetchInterval: 60_000 }
  )

  const deleteMutation = useMutation(
    (id) => rssApi.delete(id),
    {
      onSuccess: () => { qc.invalidateQueries('rss-feeds'); toast.success('Feed removed') },
    }
  )

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <p className="text-sm text-gray-500">
          RSS feeds run on the backend — no Kaggle GPU needed.
        </p>
        <Button icon={Plus} onClick={() => setShowAdd(true)}>Add Feed</Button>
      </div>

      {isLoading ? (
        <div className="text-center py-16 text-gray-600">Loading feeds...</div>
      ) : !feeds?.length ? (
        <div className="card text-center py-16">
          <Rss size={32} className="mx-auto text-gray-700 mb-3" />
          <p className="text-gray-500 mb-4">No RSS feeds added yet.</p>
          <Button icon={Plus} onClick={() => setShowAdd(true)}>Add Your First Feed</Button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {feeds.map(feed => (
            <div key={feed.id} className="card">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-lg bg-orange-500/20 flex items-center justify-center flex-shrink-0">
                    <Rss size={16} className="text-orange-400" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-gray-100">{feed.name}</p>
                    <a href={feed.url} target="_blank" rel="noreferrer"
                      className="text-xs text-brand-400 hover:text-brand-300 truncate block max-w-xs">
                      {feed.url}
                    </a>
                  </div>
                </div>
                <Button size="sm" variant="danger" icon={Trash2}
                  loading={deleteMutation.isLoading}
                  onClick={() => deleteMutation.mutate(feed.id)} />
              </div>
              <div className="mt-3 flex gap-4 text-xs text-gray-500">
                <span>Summary: {feed.summary_frequency} at {feed.summary_time}</span>
                <span>TZ: {feed.timezone}</span>
              </div>
              {feed.last_fetched_at && (
                <p className="text-xs text-gray-600 mt-2">
                  Last fetched: {formatDate(feed.last_fetched_at)}
                </p>
              )}
            </div>
          ))}
        </div>
      )}

      <Modal isOpen={showAdd} onClose={() => setShowAdd(false)} title="Add RSS Feed" size="lg">
        <AddFeedForm onSuccess={() => setShowAdd(false)} />
      </Modal>
    </div>
  )
}
