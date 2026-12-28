import React, { useEffect, useState } from 'react'
import { symptomApi } from '../../api/endpoints'
import { useToast } from '../../context/ToastContext'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import EmptyState from '../../components/common/EmptyState'

export default function SymptomAnalysis() {
  const [symptoms, setSymptoms] = useState([])
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState([])
  const [notes, setNotes] = useState('')
  const [assessments, setAssessments] = useState([])
  const [correlations, setCorrelations] = useState(null)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const toast = useToast()

  const load = async () => {
    setLoading(true)
    try {
      const [syms, asmts] = await Promise.all([symptomApi.list(''), symptomApi.listAssessments()])
      setSymptoms(syms.data)
      setAssessments(asmts.data)
    } catch { toast.error('Failed to load symptoms') }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const handleSearch = async val => {
    setSearch(val)
    try {
      const { data } = await symptomApi.list(val)
      setSymptoms(data)
    } catch {}
  }

  const toggleSymptom = async name => {
    if (selected.includes(name)) {
      setSelected(s => s.filter(x => x !== name))
      setCorrelations(null)
    } else {
      setSelected(s => [...s, name])
      try {
        const { data } = await symptomApi.correlations(name)
        setCorrelations(data)
      } catch {}
    }
  }

  const handleSubmit = async () => {
    if (selected.length === 0) { toast.error('Please select at least one symptom'); return }
    setSubmitting(true)
    try {
      await symptomApi.submitAssessment({ symptom_names: selected, assessment_notes: notes })
      toast.success('Assessment submitted')
      setSelected([])
      setNotes('')
      setCorrelations(null)
      load()
    } catch { toast.error('Submission failed') }
    finally { setSubmitting(false) }
  }

  if (loading) return <LoadingSpinner />

  const filteredSymptoms = symptoms.filter(s => s.name.includes(search.toLowerCase()))

  return (
    <div>
      <div style={{ marginBottom: '1.25rem' }}>
        <h5 style={{ margin: 0, fontWeight: 600 }}>Symptom Analysis</h5>
        <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--gray-600)' }}>Select your symptoms for analysis</p>
      </div>

      <div className="row g-3">
        <div className="col-md-7">
          <div className="card-panel mb-3">
            <div className="card-panel-header">Symptom Catalogue</div>
            <div className="card-panel-body">
              <input
                className="form-control mb-3" placeholder="🔍 Search symptoms..."
                value={search} onChange={e => handleSearch(e.target.value)}
              />
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                {filteredSymptoms.map(s => (
                  <span
                    key={s.name}
                    className={`symptom-tag${selected.includes(s.name) ? ' selected' : ''}`}
                    onClick={() => toggleSymptom(s.name)}
                    title={s.description}
                  >
                    {s.name.replace(/_/g, ' ')}
                    {selected.includes(s.name) && ' ✓'}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {correlations?.related_symptoms?.length > 0 && (
            <div className="card-panel mb-3" style={{ borderColor: 'var(--teal)', borderWidth: 2 }}>
              <div className="card-panel-header" style={{ color: 'var(--teal)' }}>
                💡 Related Symptoms for "{correlations.symptom}"
              </div>
              <div className="card-panel-body">
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem' }}>
                  {correlations.related_symptoms.map(s => (
                    <span
                      key={s} className={`symptom-tag${selected.includes(s) ? ' selected' : ''}`}
                      onClick={() => toggleSymptom(s)}
                    >{s.replace(/_/g, ' ')}</span>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>

        <div className="col-md-5">
          <div className="card-panel mb-3">
            <div className="card-panel-header">Selected Symptoms ({selected.length})</div>
            <div className="card-panel-body">
              {selected.length === 0 ? (
                <p style={{ color: 'var(--gray-600)', fontSize: '0.875rem' }}>Click symptoms on the left to select them.</p>
              ) : (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem', marginBottom: '1rem' }}>
                  {selected.map(s => (
                    <span key={s} className="symptom-tag selected" onClick={() => toggleSymptom(s)}>
                      {s.replace(/_/g, ' ')} ✕
                    </span>
                  ))}
                </div>
              )}
              <div className="mb-3">
                <label className="form-label">Notes (optional)</label>
                <textarea className="form-control" rows={2} value={notes} onChange={e => setNotes(e.target.value)} placeholder="Duration, severity, any other context..." />
              </div>
              <button className="btn-teal w-100" onClick={handleSubmit} disabled={submitting || selected.length === 0}>
                {submitting ? 'Submitting...' : '✓ Submit Assessment'}
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="card-panel">
        <div className="card-panel-header">Assessment History ({assessments.length})</div>
        <div className="card-panel-body" style={{ padding: 0 }}>
          {assessments.length === 0 ? (
            <div style={{ padding: '1.25rem' }}><EmptyState icon="📝" title="No assessments yet" /></div>
          ) : (
            <table className="table mb-0">
              <thead><tr><th>Date</th><th>Symptoms</th><th>Notes</th></tr></thead>
              <tbody>
                {assessments.map(a => {
                  let syms = []
                  try { syms = JSON.parse(a.symptoms_reported) } catch {}
                  return (
                    <tr key={a.id}>
                      <td style={{ fontSize: '0.8rem', whiteSpace: 'nowrap' }}>{new Date(a.created_at).toLocaleDateString()}</td>
                      <td><div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.3rem' }}>{syms.map(s => <span key={s} style={{ background: 'var(--teal-pale)', color: 'var(--teal)', padding: '0.1rem 0.5rem', borderRadius: 20, fontSize: '0.75rem' }}>{s.replace(/_/g, ' ')}</span>)}</div></td>
                      <td style={{ fontSize: '0.8rem', color: 'var(--gray-600)' }}>{a.assessment_notes || '—'}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  )
}
