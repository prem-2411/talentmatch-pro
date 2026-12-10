import { createContext, useContext, useEffect, useState, useCallback } from 'react'
import { api, setToken, hasToken } from './api.js'

const Ctx = createContext(null)
export const useAuth = () => useContext(Ctx)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(hasToken())

  useEffect(() => {
    if (!hasToken()) return
    api('/api/auth/me').then(setUser).catch(() => setToken(null)).finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    const out = () => setUser(null)
    window.addEventListener('tm-logout', out)
    return () => window.removeEventListener('tm-logout', out)
  }, [])

  const login = useCallback(async (email, password) => {
    const r = await api('/api/auth/login', { method: 'POST', body: { email, password } })
    setToken(r.access_token); setUser(r.user); return r.user
  }, [])
  const register = useCallback(async (payload) => {
    const r = await api('/api/auth/register', { method: 'POST', body: payload })
    setToken(r.access_token); setUser(r.user); return r.user
  }, [])
  const logout = useCallback(() => { setToken(null); setUser(null) }, [])

  return <Ctx.Provider value={{ user, loading, login, register, logout }}>{children}</Ctx.Provider>
}

export const homeFor = (role) => ({ admin: '/admin', recruiter: '/recruiter', candidate: '/candidate' }[role] || '/login')
