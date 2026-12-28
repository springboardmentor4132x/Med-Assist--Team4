import React, { createContext, useContext, useState, useEffect } from 'react'
import { authApi } from '../api/endpoints'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem('medassist_user')) } catch { return null }
  })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('medassist_token')
    if (token) {
      authApi.me()
        .then(r => { setUser(r.data); localStorage.setItem('medassist_user', JSON.stringify(r.data)) })
        .catch(() => { localStorage.removeItem('medassist_token'); localStorage.removeItem('medassist_user'); setUser(null) })
        .finally(() => setLoading(false))
    } else {
      setLoading(false)
    }
  }, [])

  const login = async (email, password) => {
    const { data } = await authApi.login({ email, password })
    localStorage.setItem('medassist_token', data.access_token)
    localStorage.setItem('medassist_user', JSON.stringify(data.user))
    setUser(data.user)
    return data.user
  }

  const logout = () => {
    localStorage.removeItem('medassist_token')
    localStorage.removeItem('medassist_user')
    setUser(null)
  }

  const refreshUser = async () => {
    const { data } = await authApi.me()
    setUser(data)
    localStorage.setItem('medassist_user', JSON.stringify(data))
    return data
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
