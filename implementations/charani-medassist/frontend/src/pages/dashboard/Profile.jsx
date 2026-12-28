import React, { useState } from 'react'
import { useAuth } from '../../context/AuthContext'
import { userApi } from '../../api/endpoints'
import { useToast } from '../../context/ToastContext'

export default function Profile() {
  const { user, refreshUser } = useAuth()
  const toast = useToast()
  const [form, setForm] = useState({ full_name: user?.full_name || '', phone: user?.phone || '', date_of_birth: user?.date_of_birth || '', gender: user?.gender || '', address: user?.address || '' })
  const [saving, setSaving] = useState(false)

  const handleSubmit = async e => {
    e.preventDefault()
    setSaving(true)
    try {
      await userApi.updateProfile(form)
      await refreshUser()
      toast.success('Profile updated')
    } catch { toast.error('Update failed') }
    finally { setSaving(false) }
  }

  const f = (k, v) => setForm(p => ({ ...p, [k]: v }))

  const roleBadge = { admin: { bg: '#7c3aed', label: 'Administrator' }, doctor: { bg: '#1e3a5f', label: 'Healthcare Professional' }, patient: { bg: '#0d9488', label: 'Patient' } }
  const badge = roleBadge[user?.role] || { bg: '#6b7280', label: user?.role }

  return (
    <div>
      <div style={{ marginBottom: '1.25rem' }}>
        <h5 style={{ margin: 0, fontWeight: 600 }}>My Profile</h5>
        <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--gray-600)' }}>View and update your personal information</p>
      </div>

      <div className="row g-3">
        <div className="col-md-4">
          <div className="card-panel">
            <div className="card-panel-body" style={{ textAlign: 'center', padding: '2rem' }}>
              <div style={{ width: 80, height: 80, borderRadius: '50%', background: 'var(--navy)', color: 'white', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '2rem', fontWeight: 700, margin: '0 auto 1rem' }}>
                {user?.full_name?.[0]?.toUpperCase()}
              </div>
              <h5 style={{ fontWeight: 700, color: 'var(--navy)', marginBottom: 4 }}>{user?.full_name}</h5>
              <div style={{ background: badge.bg, color: 'white', display: 'inline-block', padding: '0.2rem 0.75rem', borderRadius: 20, fontSize: '0.78rem', fontWeight: 600, marginBottom: '1rem' }}>
                {badge.label}
              </div>
              <div style={{ fontSize: '0.875rem', color: 'var(--gray-600)' }}>
                <div style={{ marginBottom: 6 }}>📧 {user?.email}</div>
                {user?.phone && <div style={{ marginBottom: 6 }}>📞 {user.phone}</div>}
                {user?.gender && <div style={{ marginBottom: 6 }}>👤 {user.gender}</div>}
                {user?.date_of_birth && <div>🎂 {user.date_of_birth}</div>}
              </div>
            </div>
          </div>
        </div>

        <div className="col-md-8">
          <div className="card-panel">
            <div className="card-panel-header">Edit Profile</div>
            <div className="card-panel-body">
              <form onSubmit={handleSubmit}>
                <div className="row g-3">
                  <div className="col-12">
                    <label className="form-label">Full Name</label>
                    <input className="form-control" value={form.full_name} onChange={e => f('full_name', e.target.value)} />
                  </div>
                  <div className="col-md-6">
                    <label className="form-label">Phone</label>
                    <input type="tel" className="form-control" value={form.phone} onChange={e => f('phone', e.target.value)} />
                  </div>
                  <div className="col-md-6">
                    <label className="form-label">Date of Birth</label>
                    <input type="date" className="form-control" value={form.date_of_birth} onChange={e => f('date_of_birth', e.target.value)} />
                  </div>
                  <div className="col-md-6">
                    <label className="form-label">Gender</label>
                    <select className="form-select" value={form.gender} onChange={e => f('gender', e.target.value)}>
                      <option value="">Select</option>
                      <option>Male</option><option>Female</option><option>Other</option>
                    </select>
                  </div>
                  <div className="col-12">
                    <label className="form-label">Address</label>
                    <textarea className="form-control" rows={2} value={form.address} onChange={e => f('address', e.target.value)} />
                  </div>
                </div>

                <div style={{ marginTop: '1.25rem' }}>
                  <div style={{ padding: '0.75rem', background: 'var(--gray-50)', borderRadius: 8, marginBottom: '1rem', fontSize: '0.8rem', color: 'var(--gray-600)' }}>
                    <strong>Read-only:</strong> Email ({user?.email}) and role ({user?.role}) cannot be changed from this page.
                  </div>
                  <button type="submit" className="btn-teal" disabled={saving}>
                    {saving ? '⏳ Saving...' : '✓ Save Changes'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
