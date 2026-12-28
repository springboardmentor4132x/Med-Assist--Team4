import React, { useEffect, useState } from 'react'
import { medicalApi, userApi } from '../../api/endpoints'
import { useToast } from '../../context/ToastContext'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import EmptyState from '../../components/common/EmptyState'

export default function AccessManagement() {
  const [permissions, setPermissions] = useState([])
  const [doctors, setDoctors] = useState([])
  const [loading, setLoading] = useState(true)
  const [doctorId, setDoctorId] = useState('')
  const [granting, setGranting] = useState(false)
  const toast = useToast()

  const load = async () => {
    setLoading(true)
    try {
      const [perms, docs] = await Promise.all([
        medicalApi.listAccess(),
        userApi.listDoctors(),
      ])
      setPermissions(perms.data)
      setDoctors(docs.data)
    } catch { toast.error('Failed to load access data') }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const handleGrant = async () => {
    if (!doctorId) return
    setGranting(true)
    try {
      await medicalApi.grantAccess(Number(doctorId))
      toast.success('Access granted')
      setDoctorId('')
      load()
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed to grant access') }
    finally { setGranting(false) }
  }

  const handleRevoke = async id => {
    if (!confirm('Revoke this access?')) return
    try {
      await medicalApi.revokeAccess(id)
      toast.success('Access revoked')
      load()
    } catch { toast.error('Failed to revoke') }
  }

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <div style={{ marginBottom: '1.25rem' }}>
        <h5 style={{ margin: 0, fontWeight: 600 }}>Access Management</h5>
        <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--gray-600)' }}>Control who can view your medical records</p>
      </div>

      <div className="card-panel mb-3">
        <div className="card-panel-header">Grant Access to a Healthcare Professional</div>
        <div className="card-panel-body">
          {doctors.length === 0 ? (
            <p style={{ color: 'var(--gray-600)', fontSize: '0.875rem' }}>No doctors available. Enter a doctor ID directly.</p>
          ) : (
            <div className="d-flex gap-3 align-items-end flex-wrap">
              <div style={{ flex: 1, minWidth: 200 }}>
                <label className="form-label">Select Doctor / Professional</label>
                <select className="form-select" value={doctorId} onChange={e => setDoctorId(e.target.value)}>
                  <option value="">— Choose a doctor —</option>
                  {doctors.map(d => <option key={d.id} value={d.id}>{d.full_name} ({d.email})</option>)}
                </select>
              </div>
              <button className="btn-teal" onClick={handleGrant} disabled={!doctorId || granting}>
                {granting ? 'Granting...' : '🔓 Grant Access'}
              </button>
            </div>
          )}
        </div>
      </div>

      <div className="card-panel">
        <div className="card-panel-header">Active Access Permissions ({permissions.length})</div>
        <div className="card-panel-body" style={{ padding: 0 }}>
          {permissions.length === 0 ? (
            <div style={{ padding: '1.25rem' }}>
              <EmptyState icon="🔒" title="No access granted" message="You have not granted any healthcare professionals access to your records." />
            </div>
          ) : (
            <table className="table mb-0">
              <thead><tr><th>Doctor ID</th><th>Granted On</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                {permissions.map(p => (
                  <tr key={p.id}>
                    <td>Doctor #{p.doctor_id}</td>
                    <td style={{ fontSize: '0.875rem' }}>{new Date(p.granted_at).toLocaleDateString()}</td>
                    <td><span style={{ background: '#dcfce7', color: '#166534', padding: '0.1rem 0.5rem', borderRadius: 20, fontSize: '0.75rem', fontWeight: 600 }}>Active</span></td>
                    <td>
                      <button onClick={() => handleRevoke(p.doctor_id)} className="btn btn-sm btn-outline-danger">🔒 Revoke</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  )
}
