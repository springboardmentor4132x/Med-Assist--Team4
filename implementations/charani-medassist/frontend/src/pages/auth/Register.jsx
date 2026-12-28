import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { authApi } from '../../api/endpoints'
import { useToast } from '../../context/ToastContext'

export default function Register() {
  const [form, setForm] = useState({ email: '', full_name: '', password: '', confirm: '', role: 'patient', phone: '', date_of_birth: '', gender: '' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const toast = useToast()
  const navigate = useNavigate()

  const handleSubmit = async e => {
    e.preventDefault()
    setError('')
    if (form.password !== form.confirm) { setError('Passwords do not match.'); return }
    if (form.password.length < 8) { setError('Password must be at least 8 characters.'); return }
    setLoading(true)
    try {
      const { password, confirm, ...rest } = form
      await authApi.register({ ...rest, password })
      toast.success('Account created! Please sign in.')
      navigate('/login')
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed.')
    } finally {
      setLoading(false)
    }
  }

  const f = (k, v) => setForm(prev => ({ ...prev, [k]: v }))

  return (
    <div className="auth-page">
      <div className="auth-card" style={{ maxWidth: 500 }}>
        <div className="auth-logo">
          <div className="logo-icon">🏥</div>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--navy)', marginBottom: 4 }}>Create Account</h2>
          <p style={{ color: 'var(--gray-600)', fontSize: '0.875rem', margin: 0 }}>Join MedAssist AI</p>
        </div>

        {error && <div className="alert alert-danger" style={{ fontSize: '0.875rem', borderRadius: 8 }}>{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="row g-3">
            <div className="col-12">
              <label className="form-label">Full Name *</label>
              <input type="text" required className="form-control" value={form.full_name} onChange={e => f('full_name', e.target.value)} placeholder="John Doe" />
            </div>
            <div className="col-12">
              <label className="form-label">Email Address *</label>
              <input type="email" required className="form-control" value={form.email} onChange={e => f('email', e.target.value)} placeholder="you@example.com" />
            </div>
            <div className="col-md-6">
              <label className="form-label">Password *</label>
              <input type="password" required className="form-control" value={form.password} onChange={e => f('password', e.target.value)} placeholder="Min. 8 characters" />
            </div>
            <div className="col-md-6">
              <label className="form-label">Confirm Password *</label>
              <input type="password" required className="form-control" value={form.confirm} onChange={e => f('confirm', e.target.value)} placeholder="Repeat password" />
            </div>
            <div className="col-md-6">
              <label className="form-label">Role</label>
              <select className="form-select" value={form.role} onChange={e => f('role', e.target.value)}>
                <option value="patient">Patient</option>
                <option value="doctor">Doctor / Healthcare Professional</option>
              </select>
            </div>
            <div className="col-md-6">
              <label className="form-label">Gender</label>
              <select className="form-select" value={form.gender} onChange={e => f('gender', e.target.value)}>
                <option value="">Select</option>
                <option>Male</option><option>Female</option><option>Other</option>
              </select>
            </div>
            <div className="col-md-6">
              <label className="form-label">Phone</label>
              <input type="tel" className="form-control" value={form.phone} onChange={e => f('phone', e.target.value)} placeholder="+1 234 567 890" />
            </div>
            <div className="col-md-6">
              <label className="form-label">Date of Birth</label>
              <input type="date" className="form-control" value={form.date_of_birth} onChange={e => f('date_of_birth', e.target.value)} />
            </div>
          </div>

          <button type="submit" className="btn-teal w-100 mt-4" disabled={loading}
            style={{ padding: '0.65rem', fontSize: '0.9rem', borderRadius: 8, width: '100%' }}>
            {loading ? '⏳ Creating account...' : 'Create Account'}
          </button>
        </form>

        <p style={{ textAlign: 'center', marginTop: '1.25rem', fontSize: '0.875rem', color: 'var(--gray-600)' }}>
          Already have an account? <Link to="/login" style={{ color: 'var(--teal)', fontWeight: 500 }}>Sign in</Link>
        </p>
      </div>
    </div>
  )
}
