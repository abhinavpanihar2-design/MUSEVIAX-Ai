// Thin fetch wrapper. In dev, Vite proxies /api and /uploads to FastAPI. Set VITE_API_URL to override.
const BASE = import.meta.env.VITE_API_URL || ''
const TOKEN_KEY = 'museviax_token'

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (t) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY))
export const assetUrl = (path) => (path?.startsWith('http') ? path : `${BASE}${path}`)

export class ApiError extends Error {
  constructor(message, code, status) {
    super(message)
    this.code = code
    this.status = status
  }
}

async function request(path, { method = 'GET', json, form, auth = false } = {}) {
  const headers = {}
  let body
  if (json !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(json) }
  if (form) body = form
  if (auth && getToken()) headers.Authorization = `Bearer ${getToken()}`
  let res
  try {
    res = await fetch(`${BASE}${path}`, { method, headers, body })
  } catch {
    throw new ApiError('Cannot reach the Museviax server. Check that the backend is running on port 8000.', 'network', 0)
  }
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    if (res.status === 401 && auth) { setToken(null); window.dispatchEvent(new Event('museviax:logout')) }
    const e = data?.error
    throw new ApiError(e?.message || `Request failed (${res.status}).`, e?.code || 'error', res.status)
  }
  return data
}

export const api = {
  health: () => request('/api/health'),
  stores: () => request('/api/public/stores'),
  analyze: (file, storeSlug, consent) => {
    const form = new FormData()
    form.append('image', file, file.name || 'outfit.jpg')
    form.append('store_slug', storeSlug)
    form.append('consent_store_image', consent ? 'true' : 'false')
    return request('/api/stylist/analyze', { method: 'POST', form })
  },
  session: (id) => request(`/api/stylist/sessions/${id}`),
  click: (session_id, recommendation_id) =>
    request('/api/stylist/interactions', { method: 'POST', json: { session_id, recommendation_id, interaction_type: 'click' } }),
  register: (b) => request('/api/auth/register', { method: 'POST', json: b }),
  login: (b) => request('/api/auth/login', { method: 'POST', json: b }),
  me: () => request('/api/auth/me', { auth: true }),
  products: (params) => request(`/api/owner/products?${new URLSearchParams(params)}`, { auth: true }),
  createProduct: (b) => request('/api/owner/products', { method: 'POST', json: b, auth: true }),
  updateProduct: (id, b) => request(`/api/owner/products/${id}`, { method: 'PUT', json: b, auth: true }),
  deleteProduct: (id) => request(`/api/owner/products/${id}`, { method: 'DELETE', auth: true }),
  uploadImage: (id, file) => {
    const form = new FormData()
    form.append('image', file)
    return request(`/api/owner/products/${id}/images`, { method: 'POST', form, auth: true })
  },
  deleteImage: (id, imageId) => request(`/api/owner/products/${id}/images/${imageId}`, { method: 'DELETE', auth: true }),
  stats: () => request('/api/owner/stats', { auth: true }),
  activity: () => request('/api/owner/activity', { auth: true }),
  sessionImage: async (id) => {
    const res = await fetch(`${BASE}/api/owner/sessions/${id}/image`, { headers: { Authorization: `Bearer ${getToken()}` } })
    if (!res.ok) throw new ApiError('No photo was saved for this session.', 'image_not_found', res.status)
    return URL.createObjectURL(await res.blob())
  },
}

export const inr = (n) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n)
