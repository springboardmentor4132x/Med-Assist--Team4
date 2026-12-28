import React, { useEffect, useState } from 'react'
import { medicalApi } from '../../api/endpoints'
import { useToast } from '../../context/ToastContext'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import EmptyState from '../../components/common/EmptyState'

export default function MyPatients() {
  const [patients, setPatients] = useState([])
  const [selected, setSelected] = useState(null)
  const [records, setRecords] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadingRecords, setLoadingRecords] = useState(false)
  const toast = useToast()

  useEffect(() => {
    medicalApi.myPatients()
      .then(({ data }) => setPatients(data.filter(Boolean)))
      .catch(() => toast.error('Failed to load patients'))
      .finally(() => setLoading(false))
  }, [])

  const loadRecords = async patient => {
    setSelected(patient)
    setLoadingRecords(true)
    try {
      const { data } = await medicalApi.getPatientRecords(patient.id)
      setRecords(data)
    } catch { toast.error('Failed to load records') }
    finally { setLoadingRecords(false) }
  }

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <div style={{ marginBottom: '1.25rem' }}>
        <h5 style={{ margin: 0, fontWeight: 600 }}>My Patients</h5>
        <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--gray-600)' }}>Patients who have granted you access to their records</p>
      </div>

      {patients.length === 0 ? (
        <EmptyState icon="👥" title="No patients yet" message="No patients have granted you access to their medical records." />
      ) : (
        <div className="row g-3">
          <div className="col-md-4">
            <div className="card-panel">
              <div className="card-panel-header">Patients ({patients.length})</div>
              {patients.map(p => (
                <div key={p.id} onClick={() => loadRecords(p)} style={{
                  padding: '0.75rem 1rem', cursor: 'pointer', borderBottom: '1px solid var(--gray-100)',
                  background: selected?.id === p.id ? 'var(--teal-pale)' : 'white',
                  borderLeft: selected?.id === p.id ? '3px solid var(--teal)' : '3px solid transparent',
                }}>
                  <div style={{ fontWeight: 500, fontSize: '0.875rem' }}>{p.full_name}</div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--gray-600)' }}>{p.email}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="col-md-8">
            {!selected ? (
              <div className="card-panel" style={{ background: 'var(--gray-50)' }}>
                <div className="card-panel-body" style={{ textAlign: 'center', padding: '3rem', color: 'var(--gray-600)' }}>
                  <div style={{ fontSize: '2.5rem', marginBottom: '1rem' }}>📋</div>
                  <div>Select a patient to view their medical records.</div>
                </div>
              </div>
            ) : (
              <div className="card-panel">
                <div className="card-panel-header">
                  {selected.full_name}'s Records
                  <span style={{ fontSize: '0.78rem', color: 'var(--gray-600)' }}>{selected.email}</span>
                </div>
                <div className="card-panel-body" style={{ padding: loadingRecords ? '1.25rem' : 0 }}>
                  {loadingRecords ? <LoadingSpinner /> : records.length === 0 ? (
                    <div style={{ padding: '1.25rem' }}><EmptyState icon="📋" title="No records" /></div>
                  ) : (
                    <table className="table mb-0">
                      <thead><tr><th>Diagnosis</th><th>Visit Date</th><th>Doctor</th></tr></thead>
                      <tbody>
                        {records.map(r => (
                          <tr key={r.id}>
                            <td><strong>{r.diagnosis}</strong></td>
                            <td style={{ fontSize: '0.875rem' }}>{r.visit_date || '—'}</td>
                            <td style={{ fontSize: '0.875rem' }}>{r.doctor_name || '—'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
