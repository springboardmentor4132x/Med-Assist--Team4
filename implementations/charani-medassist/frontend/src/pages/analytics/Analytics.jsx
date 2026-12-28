import React, { useEffect, useState } from 'react'
import { analyticsApi } from '../../api/endpoints'
import { useToast } from '../../context/ToastContext'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  PieChart, Pie, Cell, LineChart, Line,
} from 'recharts'

const COLORS = ['#1e3a5f', '#0d9488', '#7c3aed', '#d97706', '#dc2626', '#059669', '#3b82f6', '#ec4899']

export default function Analytics() {
  const [summary, setSummary] = useState(null)
  const [diseaseData, setDiseaseData] = useState([])
  const [symptomData, setSymptomData] = useState([])
  const [riskData, setRiskData] = useState([])
  const [loading, setLoading] = useState(true)
  const toast = useToast()

  useEffect(() => {
    Promise.all([
      analyticsApi.summary(),
      analyticsApi.diseaseDistrib(),
      analyticsApi.symptomTrends(),
      analyticsApi.riskDistrib(),
    ])
      .then(([s, d, sy, r]) => {
        setSummary(s.data)
        setDiseaseData(d.data)
        setSymptomData(sy.data)
        setRiskData(r.data)
      })
      .catch(() => toast.error('Failed to load analytics'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner text="Loading analytics..." />

  const statCards = [
    { label: 'Total Users', value: summary?.total_users, icon: '👥', color: '#1e3a5f' },
    { label: 'Patients', value: summary?.total_patients, icon: '🏥', color: '#0d9488' },
    { label: 'Doctors', value: summary?.total_doctors, icon: '👨‍⚕️', color: '#7c3aed' },
    { label: 'Medical Records', value: summary?.total_medical_records, icon: '📋', color: '#d97706' },
    { label: 'Assessments', value: summary?.total_assessments, icon: '📊', color: '#059669' },
    { label: 'Predictions', value: summary?.total_predictions, icon: '🤖', color: '#3b82f6' },
    { label: 'Risk Assessments', value: summary?.total_risk_assessments, icon: '⚠️', color: '#dc2626' },
    { label: 'Emergencies', value: summary?.total_emergencies, icon: '🚨', color: '#be185d' },
  ]

  return (
    <div>
      <div style={{ marginBottom: '1.25rem' }}>
        <h5 style={{ margin: 0, fontWeight: 600 }}>Platform Analytics</h5>
        <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--gray-600)' }}>Real-time statistics from the platform database</p>
      </div>

      <div className="row g-3 mb-4">
        {statCards.map(c => (
          <div key={c.label} className="col-md-3 col-sm-6">
            <div className="stat-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <div className="stat-value">{c.value ?? 0}</div>
                  <div className="stat-label">{c.label}</div>
                </div>
                <div className="stat-icon" style={{ background: c.color + '20', color: c.color }}>{c.icon}</div>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="row g-3 mb-3">
        <div className="col-md-6">
          <div className="card-panel">
            <div className="card-panel-header">Disease Distribution (Top 10)</div>
            <div className="card-panel-body">
              {diseaseData.length === 0 ? (
                <div style={{ textAlign: 'center', color: 'var(--gray-600)', padding: '2rem', fontSize: '0.875rem' }}>No prediction data yet</div>
              ) : (
                <ResponsiveContainer width="100%" height={260}>
                  <BarChart data={diseaseData} margin={{ top: 5, right: 10, left: -10, bottom: 60 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                    <XAxis dataKey="disease" angle={-35} textAnchor="end" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#0d9488" radius={[4,4,0,0]} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>
        </div>

        <div className="col-md-6">
          <div className="card-panel">
            <div className="card-panel-header">Top Reported Symptoms</div>
            <div className="card-panel-body">
              {symptomData.length === 0 ? (
                <div style={{ textAlign: 'center', color: 'var(--gray-600)', padding: '2rem', fontSize: '0.875rem' }}>No assessment data yet</div>
              ) : (
                <ResponsiveContainer width="100%" height={260}>
                  <BarChart data={symptomData} layout="vertical" margin={{ top: 5, right: 10, left: 60, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis dataKey="symptom" type="category" tick={{ fontSize: 11 }} width={80} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#1e3a5f" radius={[0,4,4,0]} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="row g-3">
        <div className="col-md-5">
          <div className="card-panel">
            <div className="card-panel-header">Risk Severity Distribution</div>
            <div className="card-panel-body">
              {riskData.length === 0 ? (
                <div style={{ textAlign: 'center', color: 'var(--gray-600)', padding: '2rem', fontSize: '0.875rem' }}>No risk assessment data yet</div>
              ) : (
                <ResponsiveContainer width="100%" height={240}>
                  <PieChart>
                    <Pie data={riskData} dataKey="count" nameKey="severity" cx="50%" cy="50%" outerRadius={90} label={({ severity, percent }) => `${severity} ${(percent*100).toFixed(0)}%`}>
                      {riskData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>
        </div>

        <div className="col-md-7">
          <div className="card-panel">
            <div className="card-panel-header">Platform Summary</div>
            <div className="card-panel-body">
              <table className="table" style={{ marginBottom: 0 }}>
                <tbody>
                  {[
                    ['Total Users', summary?.total_users ?? 0],
                    ['Active Patients', summary?.total_patients ?? 0],
                    ['Healthcare Professionals', summary?.total_doctors ?? 0],
                    ['Medical Records', summary?.total_medical_records ?? 0],
                    ['Symptom Assessments', summary?.total_assessments ?? 0],
                    ['Disease Predictions', summary?.total_predictions ?? 0],
                    ['Risk Assessments', summary?.total_risk_assessments ?? 0],
                    ['Emergency Cases', summary?.total_emergencies ?? 0],
                  ].map(([label, val]) => (
                    <tr key={label}>
                      <td style={{ fontSize: '0.875rem', color: 'var(--gray-700)' }}>{label}</td>
                      <td style={{ fontSize: '0.875rem', fontWeight: 600, textAlign: 'right', color: 'var(--navy)' }}>{val}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
