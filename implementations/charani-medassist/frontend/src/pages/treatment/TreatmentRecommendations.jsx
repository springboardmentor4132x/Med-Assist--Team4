import React, { useEffect, useState } from 'react'
import { riskApi } from '../../api/endpoints'
import { useToast } from '../../context/ToastContext'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import EmptyState from '../../components/common/EmptyState'
import SeverityBadge from '../../components/common/SeverityBadge'
import { Link } from 'react-router-dom'

export default function TreatmentRecommendations() {
  const [recommendations, setRecommendations] = useState([])
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)
  const toast = useToast()

  useEffect(() => {
    riskApi.listRecs()
      .then(({ data }) => { setRecommendations(data); if (data.length > 0) setSelected(data[0]) })
      .catch(() => toast.error('Failed to load recommendations'))
      .finally(() => setLoading(false))
  }, [])

  const parseJson = s => { try { return JSON.parse(s) } catch { return [] } }

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <div style={{ marginBottom: '1.25rem' }}>
        <h5 style={{ margin: 0, fontWeight: 600 }}>Treatment Recommendations</h5>
        <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--gray-600)' }}>Personalized health guidance based on your risk assessments</p>
      </div>

      <div className="alert" style={{ background: '#eff6ff', border: 'none', borderLeft: '4px solid #3b82f6', borderRadius: 8, fontSize: '0.825rem', color: '#1e40af', marginBottom: '1.25rem' }}>
        💊 <strong>Important:</strong> These recommendations are general health guidance and do not constitute medical prescriptions. Always consult a qualified healthcare professional before making health decisions.
      </div>

      {recommendations.length === 0 ? (
        <EmptyState icon="💊" title="No recommendations yet"
          message="Complete a risk assessment to receive personalized health recommendations."
          action={<Link to="/risk" className="btn-teal" style={{ display: 'inline-block', textDecoration: 'none', padding: '0.5rem 1.25rem', borderRadius: 8 }}>⚠️ Start Risk Assessment</Link>}
        />
      ) : (
        <div className="row g-3">
          <div className="col-md-4">
            <div className="card-panel">
              <div className="card-panel-header">History ({recommendations.length})</div>
              <div style={{ maxHeight: 400, overflowY: 'auto' }}>
                {recommendations.map(r => (
                  <div
                    key={r.id}
                    onClick={() => setSelected(r)}
                    style={{
                      padding: '0.75rem 1rem', cursor: 'pointer', borderBottom: '1px solid var(--gray-100)',
                      background: selected?.id === r.id ? 'var(--teal-pale)' : 'white',
                      borderLeft: selected?.id === r.id ? '3px solid var(--teal)' : '3px solid transparent',
                    }}
                  >
                    <div style={{ fontSize: '0.8rem', color: 'var(--gray-600)' }}>{new Date(r.created_at).toLocaleDateString()}</div>
                    <div style={{ fontSize: '0.875rem', fontWeight: 500, color: 'var(--navy)', marginTop: 2 }}>
                      {parseJson(r.recommendations).length} recommendation(s)
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="col-md-8">
            {selected && (
              <div className="card-panel">
                <div className="card-panel-header">
                  Recommendation Details
                  <span style={{ fontSize: '0.78rem', color: 'var(--gray-600)' }}>{new Date(selected.created_at).toLocaleDateString()}</span>
                </div>
                <div className="card-panel-body">
                  <Section title="✅ Recommendations" items={parseJson(selected.recommendations)} color="#059669" bg="#dcfce7" />
                  {parseJson(selected.warnings).length > 0 && <Section title="⚠️ Warnings" items={parseJson(selected.warnings)} color="#b45309" bg="#fef9c3" />}
                  {parseJson(selected.lifestyle_tips).length > 0 && <Section title="🌿 Lifestyle Tips" items={parseJson(selected.lifestyle_tips)} color="#0d9488" bg="var(--teal-pale)" />}
                  {selected.general_guidance && (
                    <div style={{ marginBottom: '1rem' }}>
                      <div style={{ fontWeight: 600, fontSize: '0.875rem', marginBottom: 6 }}>📋 General Guidance</div>
                      <p style={{ fontSize: '0.875rem', color: 'var(--gray-700)', margin: 0 }}>{selected.general_guidance}</p>
                    </div>
                  )}
                  <div style={{ padding: '0.75rem', background: 'var(--gray-50)', borderRadius: 8, fontSize: '0.78rem', color: 'var(--gray-600)', borderTop: '1px solid var(--gray-200)', marginTop: '0.5rem' }}>
                    {selected.disclaimer}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

function Section({ title, items, color, bg }) {
  if (!items?.length) return null
  return (
    <div style={{ marginBottom: '1rem' }}>
      <div style={{ fontWeight: 600, fontSize: '0.875rem', marginBottom: 8 }}>{title}</div>
      {items.map((item, i) => (
        <div key={i} style={{ display: 'flex', gap: '0.5rem', marginBottom: 6, padding: '0.5rem 0.75rem', background: bg, borderRadius: 8 }}>
          <span style={{ color, flexShrink: 0 }}>•</span>
          <span style={{ fontSize: '0.875rem', color: 'var(--gray-700)' }}>{item}</span>
        </div>
      ))}
    </div>
  )
}
