import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api, getToken, setToken } from './api'

const Ctx = createContext(null)
export const useAuth = () => useContext(Ctx)

export function AuthProvider({ children }) {
  const [state, setState] = useState({ user: null, store: null, loading: !!getToken() })

  const logout = useCallback(() => { setToken(null); setState({ user: null, store: null, loading: false }) }, [])

  useEffect(() => {
    if (getToken()) api.me().then((d) => setState({ ...d, loading: false })).catch(logout)
    window.addEventListener('museviax:logout', logout)
    return () => window.removeEventListener('museviax:logout', logout)
  }, [logout])

  const finish = (d) => { setToken(d.access_token); setState({ user: d.user, store: d.store, loading: false }); return d }
  const value = {
    ...state, logout,
    login: async (email, password) => finish(await api.login({ email, password })),
    register: async (body) => finish(await api.register(body)),
  }
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
