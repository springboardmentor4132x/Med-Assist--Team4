import React, { useEffect, useState } from 'react'
import { medicalApi } from '../../api/endpoints'
import { useToast } from '../../context/ToastContext'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import EmptyState from '../../components/common/EmptyState'

const EMPTY_FORM = { diagnosis: '', medications: '', allergies: '', notes: '', visit_date: '', doctor_name: '', record_type: 'general' }

export default function MedicalHistory() {
  const [records, setRecords] = useState([])
  const [loading, setLoading] = useState(true)
  const [modal, setModal] = useState(null)  // null | 'add' | 'edit'
  const [form, setForm] = useState(EMPTY_FORM)
  const [editId, setEditId] = useState(null)
  const [saving, setSaving] = useState(false)
  const [page, setPage] = useState(0)
  const toast = useToast()
  const LIMIT = 10

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await medicalApi.listRecords(page * LIMIT, LIMIT)
      setRecords(data)
    } catch { toast.error('Failed to load records') }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [page])

  const openAdd = () => { setForm(EMPTY_FORM); setEditId(null); setModal('add') }
  const openEdit = r => { setForm({ diagnosis: r.diagnosis, medications: r.medications || '', allergies: r.allergies || '', notes: r.notes || '', visit_date: r.visit_date || '', doctor_name: r.doctor_name || '', record_type: r.record_type || 'general' }); setEditId(r.id); setModal('edit') }

  const handleSubmit = async e => {
    e.preventDefault()
    setSaving(true)
    try {
      if (modal === 'add') {
        await medicalApi.createRecord(form)
        toast.success('Record added')
      } else {
        await medicalApi.updateRecord(editId, form)
        toast.success('Record updated')
      }
      setModal(null)
      load()
    } catch (err) { toast.error(err.response?.data?.detail || 'Save failed') }
    finally { setSaving(false) }
  }

  const handleDelete = async id => {
    if (!confirm('Delete this record?')) return
    try {
      await medicalApi.deleteRecord(id)
      toast.success('Record deleted')
      load()
    } catch { toast.error('Delete failed') }
  }

  const f = (k, v) => setForm(p => ({ ...p, [k]: v }))

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
        <div>
          <h5 style={{ margin: 0, fontWeight: 600 }}>Medical History</h5>
          <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--gray-600)' }}>Your personal medical records</p>
        </div>
        <button className="btn-teal" onClick={openAdd}>+ Add Record</button>
      </div>

      {loading ? <LoadingSpinner /> : records.length === 0 ? (
        <EmptyState icon="📋" title="No medical records" message="Add your first medical record to begin tracking your health history."
          action={<button className="btn-teal" onClick={openAdd}>+ Add Record</button>} />
      ) : (
        <>
          <div className="card-panel">
            <div className="card-panel-body" style={{ padding: 0 }}>
              <table className="table mb-0">
                <thead>
                  <tr><th>Diagnosis</th><th>Visit Date</th><th>Doctor</th><th>Type</th><th>Actions</th></tr>
                </thead>
                <tbody>
                  {records.map(r => (
                    <tr key={r.id}>
                      <td><strong>{r.diagnosis}</strong>{r.medications && <div style={{ fontSize: '0.78rem', color: 'var(--gray-600)' }}>💊 {r.medications}</div>}</td>
                      <td style={{ fontSize: '0.875rem' }}>{r.visit_date || '—'}</td>
                      <td style={{ fontSize: '0.875rem' }}>{r.doctor_name || '—'}</td>
                      <td><span style={{ background: 'var(--gray-100)', padding: '0.1rem 0.5rem', borderRadius: 20, fontSize: '0.75rem' }}>{r.record_type}</span></td>
                      <td>
                        <button onClick={() => openEdit(r)} style={{ background: 'none', border: 'none', color: 'var(--teal)', cursor: 'pointer', marginRight: 8 }}>✏️</button>
                        <button onClick={() => handleDelete(r.id)} style={{ background: 'none', border: 'none', color: 'var(--danger)', cursor: 'pointer' }}>🗑️</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '1rem', fontSize: '0.875rem' }}>
            <button className="btn btn-outline-secondary btn-sm" onClick={() => setPage(p => Math.max(0, p-1))} disabled={page === 0}>← Previous</button>
            <span style={{ color: 'var(--gray-600)' }}>Page {page + 1}</span>
            <button className="btn btn-outline-secondary btn-sm" onClick={() => setPage(p => p+1)} disabled={records.length < LIMIT}>Next →</button>
          </div>
        </>
      )}

      {modal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 2000 }}>
          <div style={{ background: 'white', borderRadius: 12, padding: '2rem', width: '100%', maxWidth: 520, maxHeight: '90vh', overflowY: 'auto' }}>
            <h5 style={{ marginBottom: '1.25rem', fontWeight: 600 }}>{modal === 'add' ? 'Add Medical Record' : 'Edit Medical Record'}</h5>
            <form onSubmit={handleSubmit}>
              <div className="mb-3">
                <label className="form-label">Diagnosis *</label>
                <input required className="form-control" value={form.diagnosis} onChange={e => f('diagnosis', e.target.value)} />
              </div>
              <div className="row g-3 mb-3">
                <div className="col-md-6">
                  <label className="form-label">Visit Date</label>
                  <input type="date" className="form-control" value={form.visit_date} onChange={e => f('visit_date', e.target.value)} />
                </div>
                <div className="col-md-6">
                  <label className="form-label">Doctor Name</label>
                  <input className="form-control" value={form.doctor_name} onChange={e => f('doctor_name', e.target.value)} />
                </div>
              </div>
              <div className="mb-3">
                <label className="form-label">Medications</label>
                <textarea className="form-control" rows={2} value={form.medications} onChange={e => f('medications', e.target.value)} />
              </div>
              <div className="mb-3">
                <label className="form-label">Allergies</label>
                <input className="form-control" value={form.allergies} onChange={e => f('allergies', e.target.value)} />
              </div>
              <div className="mb-3">
                <label className="form-label">Notes</label>
                <textarea className="form-control" rows={2} value={form.notes} onChange={e => f('notes', e.target.value)} />
              </div>
              <div className="mb-4">
                <label className="form-label">Record Type</label>
                <select className="form-select" value={form.record_type} onChange={e => f('record_type', e.target.value)}>
                  {['general', 'consultation', 'lab_result', 'surgery', 'prescription', 'vaccination'].map(t => <option key={t}>{t}</option>)}
                </select>
              </div>
              <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'flex-end' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setModal(null)}>Cancel</button>
                <button type="submit" className="btn-teal" disabled={saving}>{saving ? 'Saving...' : 'Save Record'}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
