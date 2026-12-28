import React, { useEffect, useState } from 'react'
import { userApi } from '../../api/endpoints'
import { useToast } from '../../context/ToastContext'
import LoadingSpinner from '../../components/common/LoadingSpinner'

const ROLE_COLORS = { admin: '#7c3aed', doctor: '#1e3a5f', patient: '#0d9488' }

export default function UserManagement() {
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [stats, setStats] = useState(null)
  const toast = useToast()

  const load = async () => {
    setLoading(true)
    try {
      const [u, s] = await Promise.all([userApi.listUsers(), userApi.adminStats()])
      setUsers(u.data)
      setStats(s.data)
    } catch { toast.error('Failed to load users') }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const handleRole = async (id, role) => {
    try {
      await userApi.changeRole(id, role)
      toast.success('Role updated')
      load()
    } catch { toast.error('Failed to update role') }
  }

  const handleStatus = async (id, current) => {
    if (!confirm(`${current ? 'Deactivate' : 'Activate'} this account?`)) return
    try {
      await userApi.changeStatus(id, !current)
      toast.success(`Account ${!current ? 'activated' : 'deactivated'}`)
      load()
    } catch { toast.error('Failed to update status') }
  }

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <div style={{ marginBottom: '1.25rem' }}>
        <h5 style={{ margin: 0, fontWeight: 600 }}>User Management</h5>
        <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--gray-600)' }}>Manage registered users, roles and account status</p>
      </div>

      {stats && (
        <div className="row g-3 mb-3">
          {[
            { label: 'Total Users', value: stats.total_users, color: '#1e3a5f' },
            { label: 'Active', value: stats.active_users, color: '#059669' },
            { label: 'Patients', value: stats.by_role?.patient, color: '#0d9488' },
            { label: 'Doctors', value: stats.by_role?.doctor, color: '#7c3aed' },
          ].map(s => (
            <div key={s.label} className="col-md-3 col-sm-6">
              <div className="stat-card">
                <div className="stat-value" style={{ color: s.color }}>{s.value ?? 0}</div>
                <div className="stat-label">{s.label}</div>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="card-panel">
        <div className="card-panel-header">Registered Users ({users.length})</div>
        <div className="card-panel-body" style={{ padding: 0 }}>
          <div style={{ overflowX: 'auto' }}>
            <table className="table mb-0">
              <thead>
                <tr><th>User</th><th>Role</th><th>Status</th><th>Joined</th><th>Actions</th></tr>
              </thead>
              <tbody>
                {users.map(u => (
                  <tr key={u.id}>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                        <div style={{ width: 32, height: 32, borderRadius: '50%', background: ROLE_COLORS[u.role] || '#ccc', color: 'white', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 600, fontSize: '0.875rem', flexShrink: 0 }}>
                          {u.full_name[0]?.toUpperCase()}
                        </div>
                        <div>
                          <div style={{ fontWeight: 500, fontSize: '0.875rem' }}>{u.full_name}</div>
                          <div style={{ fontSize: '0.78rem', color: 'var(--gray-600)' }}>{u.email}</div>
                        </div>
                      </div>
                    </td>
                    <td>
                      <select
                        className="form-select form-select-sm"
                        value={u.role}
                        onChange={e => handleRole(u.id, e.target.value)}
                        style={{ width: 'auto', fontSize: '0.8rem' }}
                      >
                        <option value="patient">Patient</option>
                        <option value="doctor">Doctor</option>
                        <option value="admin">Admin</option>
                      </select>
                    </td>
                    <td>
                      <span style={{
                        background: u.is_active ? '#dcfce7' : '#fee2e2',
                        color: u.is_active ? '#166534' : '#991b1b',
                        padding: '0.15rem 0.6rem', borderRadius: 20, fontSize: '0.75rem', fontWeight: 600,
                      }}>
                        {u.is_active ? '✓ Active' : '✕ Inactive'}
                      </span>
                    </td>
                    <td style={{ fontSize: '0.8rem', color: 'var(--gray-600)' }}>
                      {new Date(u.created_at).toLocaleDateString()}
                    </td>
                    <td>
                      <button
                        className={`btn btn-sm ${u.is_active ? 'btn-outline-danger' : 'btn-outline-success'}`}
                        onClick={() => handleStatus(u.id, u.is_active)}
                      >
                        {u.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}
