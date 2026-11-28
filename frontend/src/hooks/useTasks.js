import { useQuery, useMutation, useQueryClient } from 'react-query'
import { tasksApi } from '../api/client'
import toast from 'react-hot-toast'

export function useTasks(status) {
  return useQuery(
    ['tasks', status],
    () => tasksApi.list(status).then(r => r.data),
    { refetchInterval: 30_000 }
  )
}

export function useTaskStats() {
  return useQuery(
    'task-stats',
    () => tasksApi.stats().then(r => r.data),
    { refetchInterval: 30_000 }
  )
}

export function useParseInstruction() {
  return useMutation((instruction) =>
    tasksApi.parse(instruction).then(r => r.data)
  )
}

export function useCreateTask() {
  const qc = useQueryClient()
  return useMutation(
    (payload) => tasksApi.create(payload).then(r => r.data),
    {
      onSuccess: () => {
        qc.invalidateQueries('tasks')
        qc.invalidateQueries('task-stats')
        toast.success('Task created successfully!')
      },
      onError: (err) => {
        toast.error(err?.response?.data?.detail || 'Failed to create task')
      },
    }
  )
}

export function usePauseTask() {
  const qc = useQueryClient()
  return useMutation(
    (id) => tasksApi.pause(id).then(r => r.data),
    {
      onSuccess: () => {
        qc.invalidateQueries('tasks')
        toast.success('Task paused')
      },
    }
  )
}

export function useResumeTask() {
  const qc = useQueryClient()
  return useMutation(
    (id) => tasksApi.resume(id).then(r => r.data),
    {
      onSuccess: () => {
        qc.invalidateQueries('tasks')
        toast.success('Task resumed')
      },
    }
  )
}

export function useRunTaskNow() {
  const qc = useQueryClient()
  return useMutation(
    (id) => tasksApi.runNow(id).then(r => r.data),
    {
      onSuccess: () => {
        qc.invalidateQueries('tasks')
        toast.success('Task queued for immediate execution!')
      },
      onError: (err) => {
        toast.error(err?.response?.data?.detail || 'Cannot run task right now')
      },
    }
  )
}

export function useDeleteTask() {
  const qc = useQueryClient()
  return useMutation(
    (id) => tasksApi.delete(id),
    {
      onSuccess: () => {
        qc.invalidateQueries('tasks')
        qc.invalidateQueries('task-stats')
        toast.success('Task deleted')
      },
      onError: () => toast.error('Failed to delete task'),
    }
  )
}
