import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import { medicalApi, riskApi, reportApi, symptomApi, userApi, analyticsApi } from '../../api/endpoints'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import SeverityBadge from '../../components/common/SeverityBadge'

function StatCard({ icon, label, value, color, to }) {
  const card = (
    <div className="stat-card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div className="stat-value">{value}</div>
          <div className="stat-label">{label}</div>
        </div>
        <div className="stat-icon" style={{ background: color + '20', color }}>
          {icon}
        </div>
      </div>
    </div>
  )
  return to ? <Link to={to} style={{ textDecoration: 'none' }}>{card}</Link> : card
}

export default function Dashboard() {
  const { user } = useAuth()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const load = async () => {
      try {
        if (user.role === 'admin') {
          const [stats, aStats] = await Promise.all([userApi.adminStats(), analyticsApi.assessmentStats()])
          setData({ type: 'admin', stats: stats.data, aStats: aStats.data })
        } else if (user.role === 'doctor') {
          const patients = await medicalApi.myPatients()
          setData({ type: 'doctor', patients: patients.data })
        } else {
          const [records, assessments, risks] = await Promise.all([
            medicalApi.listRecords(),
            symptomApi.listAssessments(),
            riskApi.listAssessments(),
          ])
          setData({
            type: 'patient',
            records: records.data,
            assessments: assessments.data,
            risks: risks.data,
          })
        }
      } catch (e) {
        console.error(e)
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [user.role])

  if (loading) return <LoadingSpinner />

  if (data?.type === 'admin') return <AdminDashboard data={data} />
  if (data?.type === 'doctor') return <DoctorDashboard data={data} />
  return <PatientDashboard data={data} user={user} />
}

function PatientDashboard({ data, user }) {
  const latestRisk = data?.risks?.[0]
  return (
    <div>
      <div style={{ marginBottom: '1.5rem' }}>
        <h4 style={{ fontWeight: 700, color: 'var(--navy)', marginBottom: 4 }}>
          Welcome back, {user.full_name} 👋
        </h4>
        <p style={{ color: 'var(--gray-600)', fontSize: '0.875rem', margin: 0 }}>Here's your health overview.</p>
      </div>

      {latestRisk?.is_emergency && (
        <div className="emergency-banner">
          <span style={{ fontSize: '1.5rem' }}>🚨</span>
          <div>
            <strong>Emergency Alert</strong>
            <div style={{ fontSize: '0.875rem', marginTop: 2 }}>{latestRisk.emergency_message}</div>
          </div>
        </div>
      )}

      <div className="row g-3 mb-4">
        <div className="col-md-3 col-sm-6">
          <StatCard icon="📋" label="Medical Records" value={data?.records?.length ?? 0} color="#1e3a5f" to="/medical" />
        </div>
        <div className="col-md-3 col-sm-6">
          <StatCard icon="🔍" label="Symptom Assessments" value={data?.assessments?.length ?? 0} color="#0d9488" to="/symptoms" />
        </div>
        <div className="col-md-3 col-sm-6">
          <StatCard icon="⚠️" label="Risk Assessments" value={data?.risks?.length ?? 0} color="#d97706" to="/risk" />
        </div>
        <div className="col-md-3 col-sm-6">
          <StatCard icon="📄" label="Reports Generated" value="—" color="#7c3aed" to="/reports" />
        </div>
      </div>

      <div className="row g-3">
        <div className="col-md-6">
          <div className="card-panel">
            <div className="card-panel-header">
              Latest Risk Assessment
              <Link to="/risk" style={{ fontSize: '0.78rem', color: 'var(--teal)' }}>View all →</Link>
            </div>
            <div className="card-panel-body">
              {latestRisk ? (
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
                    <SeverityBadge severity={latestRisk.severity} />
                    <span style={{ fontSize: '0.8rem', color: 'var(--gray-600)' }}>
                      {new Date(latestRisk.created_at).toLocaleDateString()}
                    </span>
                  </div>
                  <div style={{ marginBottom: '0.5rem' }}>
                    <span style={{ fontSize: '0.8rem', color: 'var(--gray-600)' }}>Risk Score</span>
                    <div className="progress" style={{ height: 8, borderRadius: 20, marginTop: 4 }}>
                      <div className="progress-bar" style={{
                        width: `${latestRisk.risk_score}%`,
                        background: latestRisk.risk_score >= 75 ? '#dc2626' : latestRisk.risk_score >= 50 ? '#d97706' : '#0d9488',
                        borderRadius: 20
                      }} />
                    </div>
                    <div style={{ fontSize: '0.8rem', fontWeight: 600, marginTop: 4 }}>{latestRisk.risk_score.toFixed(1)} / 100</div>
                  </div>
                </div>
              ) : (
                <p style={{ color: 'var(--gray-600)', fontSize: '0.875rem' }}>No risk assessments yet. <Link to="/risk">Start one →</Link></p>
              )}
            </div>
          </div>
        </div>

        <div className="col-md-6">
          <div className="card-panel">
            <div className="card-panel-header">Quick Actions</div>
            <div className="card-panel-body">
              <div className="d-flex flex-column gap-2">
                {[
                  { to: '/symptoms', label: '🔍 Analyze Symptoms', desc: 'Submit a symptom assessment' },
                  { to: '/prediction', label: '🤖 Predict Disease', desc: 'AI-based disease prediction' },
                  { to: '/risk', label: '⚠️ Risk Assessment', desc: 'Evaluate your health risks' },
                  { to: '/reports', label: '📄 Generate Report', desc: 'Create a health report PDF' },
                ].map(a => (
                  <Link key={a.to} to={a.to} style={{ textDecoration: 'none' }}>
                    <div style={{ padding: '0.6rem 0.75rem', borderRadius: 8, border: '1px solid var(--gray-200)', background: 'var(--gray-50)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', transition: 'all 0.15s' }}
                      onMouseEnter={e => e.currentTarget.style.background = 'var(--teal-pale)'}
                      onMouseLeave={e => e.currentTarget.style.background = 'var(--gray-50)'}>
                      <div>
                        <div style={{ fontWeight: 500, fontSize: '0.875rem', color: 'var(--gray-800)' }}>{a.label}</div>
                        <div style={{ fontSize: '0.78rem', color: 'var(--gray-600)' }}>{a.desc}</div>
                      </div>
                      <span style={{ color: 'var(--teal)' }}>→</span>
                    </div>
                  </Link>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

function DoctorDashboard({ data }) {
  return (
    <div>
      <h4 style={{ fontWeight: 700, color: 'var(--navy)', marginBottom: 4 }}>Doctor Dashboard</h4>
      <p style={{ color: 'var(--gray-600)', fontSize: '0.875rem', marginBottom: '1.5rem' }}>Patients who have granted you access.</p>
      <div className="row g-3 mb-4">
        <div className="col-md-3">
          <StatCard icon="👥" label="Accessible Patients" value={data?.patients?.length ?? 0} color="#0d9488" to="/patients" />
        </div>
      </div>
      <div className="card-panel">
        <div className="card-panel-header">My Patients</div>
        <div className="card-panel-body">
          {data?.patients?.length === 0 ? (
            <p style={{ color: 'var(--gray-600)', fontSize: '0.875rem' }}>No patients have granted you access yet.</p>
          ) : (
            <table className="table table-hover">
              <thead><tr><th>Name</th><th>Email</th><th>Actions</th></tr></thead>
              <tbody>
                {data.patients.map(p => p && (
                  <tr key={p.id}>
                    <td>{p.full_name}</td>
                    <td>{p.email}</td>
                    <td><Link to={`/patients`} style={{ color: 'var(--teal)', fontSize: '0.8rem' }}>View Records</Link></td>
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

function AdminDashboard({ data }) {
  const s = data?.stats || {}
  const a = data?.aStats || {}
  return (
    <div>
      <h4 style={{ fontWeight: 700, color: 'var(--navy)', marginBottom: '1.5rem' }}>Admin Dashboard</h4>
      <div className="row g-3 mb-4">
        <div className="col-md-3 col-sm-6"><StatCard icon="👥" label="Total Users" value={s.total_users ?? 0} color="#1e3a5f" to="/admin/users" /></div>
        <div className="col-md-3 col-sm-6"><StatCard icon="🏥" label="Patients" value={s.by_role?.patient ?? 0} color="#0d9488" /></div>
        <div className="col-md-3 col-sm-6"><StatCard icon="👨‍⚕️" label="Doctors" value={s.by_role?.doctor ?? 0} color="#7c3aed" /></div>
        <div className="col-md-3 col-sm-6"><StatCard icon="📊" label="Assessments" value={a.total_assessments ?? 0} color="#d97706" to="/analytics" /></div>
      </div>
      <div className="row g-3">
        <div className="col-md-6">
          <div className="card-panel">
            <div className="card-panel-header">Role Breakdown</div>
            <div className="card-panel-body">
              {['patient', 'doctor', 'admin'].map(role => (
                <div key={role} style={{ marginBottom: '0.75rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.875rem', marginBottom: 4 }}>
                    <span style={{ textTransform: 'capitalize' }}>{role}</span>
                    <strong>{s.by_role?.[role] ?? 0}</strong>
                  </div>
                  <div className="progress" style={{ height: 6, borderRadius: 20 }}>
                    <div className="progress-bar" style={{
                      width: `${s.total_users ? ((s.by_role?.[role] ?? 0) / s.total_users * 100) : 0}%`,
                      background: role === 'admin' ? '#1e3a5f' : role === 'doctor' ? '#7c3aed' : '#0d9488',
                    }} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
        <div className="col-md-6">
          <div className="card-panel">
            <div className="card-panel-header">Quick Links</div>
            <div className="card-panel-body d-flex flex-column gap-2">
              <Link to="/admin/users" className="btn-navy" style={{ textAlign: 'center', borderRadius: 8, padding: '0.5rem', textDecoration: 'none', display: 'block' }}>👤 Manage Users</Link>
              <Link to="/analytics" className="btn-teal" style={{ textAlign: 'center', borderRadius: 8, padding: '0.5rem', textDecoration: 'none', display: 'block' }}>📈 View Analytics</Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
