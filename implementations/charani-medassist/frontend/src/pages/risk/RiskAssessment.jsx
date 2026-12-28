import React, { useEffect, useState } from 'react'
import { riskApi, symptomApi } from '../../api/endpoints'
import { useToast } from '../../context/ToastContext'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import SeverityBadge from '../../components/common/SeverityBadge'

const INIT = { symptoms: [], age: '', has_diabetes: false, has_hypertension: false, has_heart_disease: false, is_smoker: false, bmi: '' }

export default function RiskAssessment() {
  const [form, setForm] = useState(INIT)
  const [symptoms, setSymptoms] = useState([])
  const [assessments, setAssessments] = useState([])
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const toast = useToast()

  const load = async () => {
    setLoading(true)
    try {
      const [s, a] = await Promise.all([symptomApi.list(''), riskApi.listAssessments()])
      setSymptoms(s.data)
      setAssessments(a.data)
    } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const toggleSym = name => setForm(f => ({
    ...f, symptoms: f.symptoms.includes(name) ? f.symptoms.filter(x => x !== name) : [...f.symptoms, name]
  }))

  const handleSubmit = async e => {
    e.preventDefault()
    if (form.symptoms.length === 0) { toast.error('Select at least one symptom'); return }
    setSubmitting(true)
    try {
      const payload = { ...form, age: form.age ? Number(form.age) : null, bmi: form.bmi ? Number(form.bmi) : null }
      const { data } = await riskApi.assess(payload)
      setResult(data)
      load()
      toast.success('Risk assessment complete')
    } catch { toast.error('Assessment failed') }
    finally { setSubmitting(false) }
  }

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <div style={{ marginBottom: '1.25rem' }}>
        <h5 style={{ margin: 0, fontWeight: 600 }}>Risk Assessment</h5>
        <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--gray-600)' }}>Evaluate your health risk factors</p>
      </div>

      <div className="alert" style={{ background: '#fefce8', border: 'none', borderLeft: '4px solid #d97706', borderRadius: 8, fontSize: '0.825rem', color: '#78350f', marginBottom: '1.25rem' }}>
        ⚠️ <strong>Decision Support Only:</strong> This tool is for informational purposes and does not replace professional medical advice.
      </div>

      <div className="row g-3">
        <div className="col-md-7">
          <form onSubmit={handleSubmit}>
            <div className="card-panel mb-3">
              <div className="card-panel-header">Symptoms</div>
              <div className="card-panel-body">
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem' }}>
                  {symptoms.map(s => (
                    <span key={s.name} className={`symptom-tag${form.symptoms.includes(s.name) ? ' selected' : ''}`} onClick={() => toggleSym(s.name)}>
                      {s.name.replace(/_/g, ' ')}{form.symptoms.includes(s.name) && ' ✓'}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <div className="card-panel mb-3">
              <div className="card-panel-header">Personal & Clinical Factors</div>
              <div className="card-panel-body">
                <div className="row g-3 mb-3">
                  <div className="col-md-6">
                    <label className="form-label">Age</label>
                    <input type="number" className="form-control" value={form.age} onChange={e => setForm(f => ({ ...f, age: e.target.value }))} placeholder="Years" min={1} max={120} />
                  </div>
                  <div className="col-md-6">
                    <label className="form-label">BMI</label>
                    <input type="number" className="form-control" value={form.bmi} onChange={e => setForm(f => ({ ...f, bmi: e.target.value }))} placeholder="e.g. 24.5" step="0.1" />
                  </div>
                </div>
                <div className="row g-2">
                  {[
                    { key: 'has_diabetes', label: 'Diabetes' },
                    { key: 'has_hypertension', label: 'Hypertension' },
                    { key: 'has_heart_disease', label: 'Heart Disease' },
                    { key: 'is_smoker', label: 'Smoker' },
                  ].map(({ key, label }) => (
                    <div key={key} className="col-6">
                      <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', fontSize: '0.875rem', padding: '0.4rem 0.75rem', border: '1px solid var(--gray-200)', borderRadius: 8, background: form[key] ? 'var(--teal-pale)' : 'var(--gray-50)' }}>
                        <input type="checkbox" checked={form[key]} onChange={e => setForm(f => ({ ...f, [key]: e.target.checked }))} />
                        {label}
                      </label>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <button type="submit" className="btn-teal w-100" disabled={submitting || form.symptoms.length === 0}>
              {submitting ? '⏳ Calculating...' : '⚠️ Assess Risk'}
            </button>
          </form>
        </div>

        <div className="col-md-5">
          {result ? (
            <div className="card-panel" style={{ border: `2px solid ${result.severity === 'critical' ? '#dc2626' : result.severity === 'high' ? '#d97706' : 'var(--teal)'}` }}>
              {result.is_emergency && (
                <div className="emergency-banner" style={{ borderRadius: '10px 10px 0 0', margin: 0 }}>
                  <span style={{ fontSize: '1.5rem' }}>🚨</span>
                  <div>
                    <strong>Emergency Warning</strong>
                    <div style={{ fontSize: '0.8rem', marginTop: 2 }}>{result.emergency_message}</div>
                  </div>
                </div>
              )}
              <div className="card-panel-body">
                <div style={{ textAlign: 'center', marginBottom: '1rem' }}>
                  <SeverityBadge severity={result.severity} />
                  <div style={{ fontSize: '2rem', fontWeight: 700, color: 'var(--navy)', margin: '0.5rem 0' }}>{result.risk_score.toFixed(1)}</div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--gray-600)' }}>Risk Score (out of 100)</div>
                </div>
                <div className="progress" style={{ height: 10, borderRadius: 20, marginBottom: '1rem' }}>
                  <div className="progress-bar" style={{
                    width: `${result.risk_score}%`, borderRadius: 20,
                    background: result.risk_score >= 75 ? '#dc2626' : result.risk_score >= 50 ? '#d97706' : '#0d9488',
                  }} />
                </div>
                {result.risk_factors && (
                  <div>
                    <div style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--gray-700)', marginBottom: 6 }}>Risk Factors</div>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.3rem', marginBottom: '1rem' }}>
                      {JSON.parse(result.risk_factors).map(f => (
                        <span key={f} style={{ background: '#fee2e2', color: '#991b1b', padding: '0.1rem 0.5rem', borderRadius: 20, fontSize: '0.75rem' }}>{f.replace(/_/g, ' ')}</span>
                      ))}
                    </div>
                  </div>
                )}
                <p style={{ fontSize: '0.75rem', color: 'var(--gray-600)', margin: 0 }}>{result.disclaimer}</p>
              </div>
            </div>
          ) : (
            <div className="card-panel" style={{ background: 'var(--gray-50)' }}>
              <div className="card-panel-body" style={{ textAlign: 'center', padding: '3rem 1rem', color: 'var(--gray-600)' }}>
                <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>⚠️</div>
                <div style={{ fontSize: '0.875rem' }}>Fill out the form and submit to see your risk assessment.</div>
              </div>
            </div>
          )}
        </div>
      </div>

      {assessments.length > 0 && (
        <div className="card-panel mt-3">
          <div className="card-panel-header">Assessment History</div>
          <div className="card-panel-body" style={{ padding: 0 }}>
            <table className="table mb-0">
              <thead><tr><th>Date</th><th>Score</th><th>Severity</th><th>Emergency</th></tr></thead>
              <tbody>
                {assessments.map(a => (
                  <tr key={a.id}>
                    <td style={{ fontSize: '0.8rem' }}>{new Date(a.created_at).toLocaleDateString()}</td>
                    <td><strong>{a.risk_score.toFixed(1)}</strong></td>
                    <td><SeverityBadge severity={a.severity} /></td>
                    <td>{a.is_emergency ? <span style={{ color: '#dc2626', fontWeight: 600 }}>🚨 YES</span> : <span style={{ color: '#059669' }}>No</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
