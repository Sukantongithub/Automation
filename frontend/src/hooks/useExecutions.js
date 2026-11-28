import { useQuery } from 'react-query'
import api from '../api/client'

const executionsApi = {
  list:        (status) => api.get('/executions/', { params: status ? { status } : {} }),
  stats:       ()       => api.get('/executions/stats'),
  forTask:     (taskId) => api.get(`/executions/task/${taskId}`),
  get:         (id)     => api.get(`/executions/${id}`),
}

export function useExecutions(status) {
  return useQuery(
    ['executions', status],
    () => executionsApi.list(status).then(r => r.data),
    { refetchInterval: 20_000 }
  )
}

export function useExecutionStats() {
  return useQuery(
    'execution-stats',
    () => executionsApi.stats().then(r => r.data),
    { refetchInterval: 30_000 }
  )
}

export function useTaskExecutionHistory(taskId) {
  return useQuery(
    ['task-history', taskId],
    () => executionsApi.forTask(taskId).then(r => r.data),
    { enabled: !!taskId, refetchInterval: 15_000 }
  )
}

export function useExecution(executionId) {
  return useQuery(
    ['execution', executionId],
    () => executionsApi.get(executionId).then(r => r.data),
    { enabled: !!executionId }
  )
}

export { executionsApi }
