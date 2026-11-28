import axios from 'axios'

const apiBase = import.meta.env.VITE_API_BASE_URL
  ? `${import.meta.env.VITE_API_BASE_URL.replace(/\/$/, '')}/api/v1`
  : '/api/v1'

const api = axios.create({
  baseURL: apiBase,
  timeout: 15_000,
  headers: {
    'Content-Type': 'application/json',
    ...(import.meta.env.VITE_API_KEY ? { 'X-API-Key': import.meta.env.VITE_API_KEY } : {}),
  },
})

// ----------------------------------------------------------------
// TASKS
// ----------------------------------------------------------------
export const tasksApi = {
  parse:    (instruction)      => api.post('/tasks/parse', { instruction }),
  create:   (payload)          => api.post('/tasks/', payload),
  list:     (status)           => api.get('/tasks/', { params: status ? { status } : {} }),
  get:      (id)               => api.get(`/tasks/${id}`),
  update:   (id, payload)      => api.patch(`/tasks/${id}`, payload),
  delete:   (id)               => api.delete(`/tasks/${id}`),
  pause:    (id)               => api.post(`/tasks/${id}/pause`),
  resume:   (id)               => api.post(`/tasks/${id}/resume`),
  runNow:   (id)               => api.post(`/tasks/${id}/run-now`),
  stats:    ()                 => api.get('/tasks/stats'),
  due:      ()                 => api.get('/tasks/due'),
}

// ----------------------------------------------------------------
// RSS FEEDS
// ----------------------------------------------------------------
export const rssApi = {
  create:  (payload) => api.post('/rss/', payload),
  list:    ()        => api.get('/rss/'),
  get:     (id)      => api.get(`/rss/${id}`),
  delete:  (id)      => api.delete(`/rss/${id}`),
  preview: (url)     => api.post('/rss/preview', { url }),
}

// ----------------------------------------------------------------
// HEALTH
// ----------------------------------------------------------------
export const healthApi = {
  check:   () => axios.get('/health'),
  checkDb: () => axios.get('/health/db'),
}

// ----------------------------------------------------------------
// EXECUTIONS
// ----------------------------------------------------------------
export const executionsApi = {
  list:    (status) => api.get('/executions/', { params: status ? { status } : {} }),
  stats:   ()       => api.get('/executions/stats'),
  forTask: (taskId) => api.get(`/executions/task/${taskId}`),
  get:     (id)     => api.get(`/executions/${id}`),
}

// ----------------------------------------------------------------
// NOTIFICATIONS
// ----------------------------------------------------------------
export const notificationsApi = {
  status: () => api.get('/notifications/status'),
  test:   () => api.post('/notifications/test'),
}

export default api
