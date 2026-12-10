const BASE = import.meta.env.VITE_API_URL || ''
let token = localStorage.getItem('tm_token')

export const setToken = (t) => {
  token = t
  t ? localStorage.setItem('tm_token', t) : localStorage.removeItem('tm_token')
}
export const hasToken = () => !!token

function message(detail) {
  if (!detail) return 'Something went wrong'
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((d) => `${(d.loc || []).slice(1).join('.')}: ${d.msg}`.replace(/^: /, '')).join('; ')
  return JSON.stringify(detail)
}

export async function api(path, { method = 'GET', body, form, params } = {}) {
  const url = new URL(BASE + path, window.location.origin)
  if (params) Object.entries(params).forEach(([k, v]) => v !== undefined && v !== null && v !== '' && url.searchParams.set(k, v))
  const headers = {}
  if (token) headers.Authorization = `Bearer ${token}`
  let payload
  if (form) payload = form
  else if (body !== undefined) { headers['Content-Type'] = 'application/json'; payload = JSON.stringify(body) }
  let res
  try {
    res = await fetch(url, { method, headers, body: payload })
  } catch {
    throw new Error('Cannot reach the server. Is the backend running?')
  }
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    if (res.status === 401 && token) { setToken(null); window.dispatchEvent(new Event('tm-logout')) }
    throw new Error(message(data?.detail))
  }
  return data
}

export async function openPdf(path) {
  const res = await fetch(BASE + path, { headers: { Authorization: `Bearer ${token}` } })
  if (!res.ok) throw new Error('Resume not available')
  const blob = await res.blob()
  window.open(URL.createObjectURL(blob), '_blank')
}
