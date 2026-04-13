import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' }
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('dexa_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('dexa_token')
      localStorage.removeItem('dexa_user')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

export default api

// ── Auth ──
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
}

// ── Chat ──
export const chatAPI = {
  send: (message) => api.post('/chat', { message }),
  sendVoice: (blob) => {
    const form = new FormData()
    form.append('file', blob, 'voice.wav')
    return api.post('/chat/voice', form, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
  tts: (message) => api.post('/chat/tts', { message }, { responseType: 'blob' }),
}

// ── Tasks ──
export const tasksAPI = {
  list: (status) => api.get('/tasks', { params: status ? { status } : {} }),
  create: (data) => api.post('/tasks', data),
  update: (id, data) => api.patch(`/tasks/${id}`, data),
  delete: (id) => api.delete(`/tasks/${id}`),
}

// ── Goals ──
export const goalsAPI = {
  list: (status) => api.get('/goals', { params: status ? { status } : {} }),
  create: (data) => api.post('/goals', data),
  update: (id, data) => api.patch(`/goals/${id}`, data),
  delete: (id) => api.delete(`/goals/${id}`),
}

// ── Schedule ──
export const scheduleAPI = {
  getToday: () => api.get('/schedule/today'),
  regenerate: () => api.post('/schedule/regenerate'),
  completeBlock: (taskId) => api.patch(`/schedule/block/${taskId}/complete`),
}

// ── Persona ──
export const personaAPI = {
  get: () => api.get('/persona'),
  updateEnergy: (data) => api.patch('/persona/energy', data),
}

// ── Activity ──
export const activityAPI = {
  list: (limit = 50, event_type) => api.get('/activity', { params: { limit, event_type } }),
  stats: () => api.get('/activity/stats'),
}
