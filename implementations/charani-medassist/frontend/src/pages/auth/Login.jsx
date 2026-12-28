import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'

export default function Login() {
  const [form, setForm] = useState({ email: '', password: '' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const { login } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const handleSubmit = async e => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const user = await login(form.email, form.password)
      toast.success(`Welcome back, ${user.full_name}!`)
      navigate('/dashboard')
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed. Please check your credentials.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-logo">
          <div className="logo-icon">🏥</div>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--navy)', marginBottom: 4 }}>MedAssist AI</h2>
          <p style={{ color: 'var(--gray-600)', fontSize: '0.875rem', margin: 0 }}>Sign in to your account</p>
        </div>

        {error && (
          <div className="alert alert-danger" style={{ fontSize: '0.875rem', borderRadius: 8 }}>{error}</div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="mb-3">
            <label className="form-label">Email Address</label>
            <input
              type="email" required className="form-control"
              value={form.email} onChange={e => setForm({ ...form, email: e.target.value })}
              placeholder="you@example.com"
            />
          </div>
          <div className="mb-4">
            <label className="form-label">Password</label>
            <input
              type="password" required className="form-control"
              value={form.password} onChange={e => setForm({ ...form, password: e.target.value })}
              placeholder="••••••••"
            />
          </div>
          <button type="submit" className="btn-navy w-100" disabled={loading}
            style={{ padding: '0.65rem', fontSize: '0.9rem', borderRadius: 8, width: '100%' }}>
            {loading ? '⏳ Signing in...' : 'Sign In'}
          </button>
        </form>

        <p style={{ textAlign: 'center', marginTop: '1.5rem', fontSize: '0.875rem', color: 'var(--gray-600)' }}>
          Don't have an account? <Link to="/register" style={{ color: 'var(--teal)', fontWeight: 500 }}>Register here</Link>
        </p>

      </div>
    </div>
  )
}
