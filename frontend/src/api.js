import axios from 'axios'
import router from './router'

// 与后端同源部署时用相对路径；开发模式下由 Vite 代理到 8080。
const http = axios.create({ baseURL: '/api', timeout: 20000, withCredentials: true })

http.interceptors.response.use(
  (resp) => resp,
  (error) => {
    const status = error?.response?.status
    const msg = error?.response?.data?.error || error.message
    if (status === 401) {
      if (router.currentRoute.value.name !== 'login') {
        router.push({ name: 'login', query: { redirect: router.currentRoute.value.fullPath } })
      }
    }
    return Promise.reject(new Error(msg))
  }
)

export const api = {
  login: (username, password) => http.post('/auth/login', { username, password }),
  logout: () => http.post('/auth/logout'),
  me: () => http.get('/auth/me'),
  meta: () => http.get('/meta'),

  tickets: (params) => http.get('/tickets', { params }),
  ticket: (id) => http.get(`/tickets/${id}`),
  createTicket: (payload) => http.post('/tickets', payload),
  assign: (id, payload) => http.post(`/tickets/${id}/assign`, payload),
  transfer: (id, payload) => http.post(`/tickets/${id}/transfer`, payload),
  reply: (id, body) => http.post(`/tickets/${id}/reply`, { body }),
  note: (id, body) => http.post(`/tickets/${id}/note`, { body }),
  requestSupplement: (id, body) => http.post(`/tickets/${id}/request-supplement`, { body }),
  supplement: (id, body) => http.post(`/tickets/${id}/supplement`, { body }),
  propose: (id, body) => http.post(`/tickets/${id}/propose`, { body }),
  confirm: (id, payload) => http.post(`/tickets/${id}/confirm`, payload),
  reject: (id, payload) => http.post(`/tickets/${id}/reject`, payload),
  close: (id, payload) => http.post(`/tickets/${id}/close`, payload),
  reopen: (id, reason) => http.post(`/tickets/${id}/reopen`, { reason }),
  cancel: (id, reason) => http.post(`/tickets/${id}/cancel`, { body: reason }),
  upload: (id, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return http.post(`/tickets/${id}/attachments`, fd, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  downloadUrl: (id) => `/api/attachments/${id}`,

  kbList: (params) => http.get('/kb', { params }),
  kbPublished: () => http.get('/kb/published'),
  kbDetail: (id) => http.get(`/kb/${id}`),
  kbCreate: (payload) => http.post('/kb', payload),
  kbFromTicket: (ticketId, payload) => http.post(`/kb/from-ticket/${ticketId}`, payload || {}),
  kbSubmit: (id) => http.post(`/kb/${id}/submit`),
  kbReview: (id, result, comment) => http.post(`/kb/${id}/review`, { result, comment }),
  kbArchive: (id) => http.post(`/kb/${id}/archive`),
  kbAdopt: (id) => http.post(`/kb/${id}/adopt`),

  recommend: (q) => http.get('/recommend', { params: { q } }),
  stats: (params) => http.get('/stats/summary', { params }),
  overdue: () => http.get('/stats/overdue')
}

export default http
