import React from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'

const NAV_PATIENT = [
  { label: 'Dashboard', icon: '🏠', to: '/dashboard' },
  { label: 'Medical History', icon: '📋', to: '/medical' },
  { label: 'Access Management', icon: '🔐', to: '/access' },
  { label: 'Symptom Analysis', icon: '🔍', to: '/symptoms' },
  { label: 'Disease Prediction', icon: '🤖', to: '/prediction' },
  { label: 'Risk Assessment', icon: '⚠️', to: '/risk' },
  { label: 'Recommendations', icon: '💊', to: '/treatment' },
  { label: 'Health Reports', icon: '📄', to: '/reports' },
]

const NAV_DOCTOR = [
  { label: 'Dashboard', icon: '🏥', to: '/dashboard' },
  { label: 'My Patients', icon: '👥', to: '/patients' },
  { label: 'Medical History', icon: '📋', to: '/medical' },
  { label: 'Symptom Analysis', icon: '🔍', to: '/symptoms' },
  { label: 'Disease Prediction', icon: '🤖', to: '/prediction' },
  { label: 'Risk Assessment', icon: '⚠️', to: '/risk' },
]

const NAV_ADMIN = [
  { label: 'Dashboard', icon: '📊', to: '/dashboard' },
  { label: 'User Management', icon: '👤', to: '/admin/users' },
  { label: 'Analytics', icon: '📈', to: '/analytics' },
]

export default function Sidebar() {
  const { user, logout } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const navItems =
    user?.role === 'admin' ? NAV_ADMIN :
    user?.role === 'doctor' ? NAV_DOCTOR :
    NAV_PATIENT

  const handleLogout = () => {
    logout()
    toast.info('Logged out successfully')
    navigate('/login')
  }

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <div style={{ width: 36, height: 36, background: 'linear-gradient(135deg, #0d9488, #14b8a6)', borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.1rem' }}>🏥</div>
          <div>
            <h4>MedAssist AI</h4>
            <div className="brand-sub">Healthcare Platform</div>
          </div>
        </div>
      </div>

      <nav className="sidebar-nav">
        <div className="sidebar-section-label">Navigation</div>
        {navItems.map(item => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
          >
            <span className="nav-icon">{item.icon}</span>
            {item.label}
          </NavLink>
        ))}

        <div className="sidebar-section-label" style={{ marginTop: '1rem' }}>Account</div>
        <NavLink to="/profile" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
          <span className="nav-icon">👤</span> Profile
        </NavLink>
      </nav>

      <div className="sidebar-footer">
        <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.78rem', marginBottom: '0.5rem' }}>
          Signed in as<br />
          <span style={{ color: 'white', fontWeight: 500 }}>{user?.full_name}</span>
          <span style={{ marginLeft: '0.4rem', fontSize: '0.7rem', background: 'rgba(255,255,255,0.15)', padding: '0.1rem 0.4rem', borderRadius: 20, color: 'rgba(255,255,255,0.8)' }}>{user?.role}</span>
        </div>
        <button onClick={handleLogout} className="btn-teal w-100" style={{ fontSize: '0.8rem' }}>
          🚪 Sign Out
        </button>
      </div>
    </aside>
  )
}
