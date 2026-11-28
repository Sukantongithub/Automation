import { useQuery, useMutation, useQueryClient } from 'react-query'
import { rssApi } from '../api/client'
import toast from 'react-hot-toast'

export function useRssFeeds() {
  return useQuery(
    'rss-feeds',
    () => rssApi.list().then(r => r.data),
    { refetchInterval: 60_000 }
  )
}

export function useDeleteFeed() {
  const qc = useQueryClient()
  return useMutation(
    (id) => rssApi.delete(id),
    {
      onSuccess: () => {
        qc.invalidateQueries('rss-feeds')
        toast.success('Feed removed')
      },
      onError: () => toast.error('Failed to remove feed'),
    }
  )
}

export function useCreateFeed() {
  const qc = useQueryClient()
  return useMutation(
    (payload) => rssApi.create(payload).then(r => r.data),
    {
      onSuccess: () => {
        qc.invalidateQueries('rss-feeds')
        toast.success('RSS feed added!')
      },
      onError: (err) => toast.error(err?.response?.data?.detail || 'Failed to add feed'),
    }
  )
}
