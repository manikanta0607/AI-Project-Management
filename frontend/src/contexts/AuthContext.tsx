import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, type CurrentUser, type LoginPayload } from '../services/api'

type AuthContextValue = {
  user: CurrentUser | null
  loading: boolean
  login: (payload: LoginPayload) => Promise<void>
  acceptEmployeeInvite: (token: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<CurrentUser | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('taskpilot.access_token')
    if (!token) {
      setLoading(false)
      return
    }
    api
      .me()
      .then(setUser)
      .catch(() => {
        localStorage.removeItem('taskpilot.access_token')
        localStorage.removeItem('taskpilot.refresh_token')
      })
      .finally(() => setLoading(false))
  }, [])

  const login = async (payload: LoginPayload) => {
    const tokens = await api.login(payload)
    localStorage.setItem('taskpilot.access_token', tokens.access_token)
    localStorage.setItem('taskpilot.refresh_token', tokens.refresh_token)
    setUser(await api.me())
  }

  const acceptEmployeeInvite = async (token: string, password: string) => {
    const tokens = await api.acceptEmployeeInvite(token, password)
    localStorage.setItem('taskpilot.access_token', tokens.access_token)
    localStorage.setItem('taskpilot.refresh_token', tokens.refresh_token)
    setUser(await api.me())
  }

  const logout = () => {
    localStorage.removeItem('taskpilot.access_token')
    localStorage.removeItem('taskpilot.refresh_token')
    setUser(null)
  }

  const value = useMemo(() => ({ user, loading, login, acceptEmployeeInvite, logout }), [user, loading])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used inside AuthProvider')
  }
  return context
}
