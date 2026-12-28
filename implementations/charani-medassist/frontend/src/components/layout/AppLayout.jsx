import React from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import Sidebar from './Sidebar'
import { useAuth } from '../../context/AuthContext'

const PAGE_TITLES = {
  '/dashboard': 'Dashboard',
  '/medical': 'Medical History',
  '/access': 'Access Management',
  '/patients': 'My Patients',
  '/symptoms': 'Symptom Analysis',
  '/prediction': 'Disease Prediction',
  '/risk': 'Risk Assessment',
  '/treatment': 'Treatment Recommendations',
  '/reports': 'Health Reports',
  '/analytics': 'Analytics',
  '/profile': 'My Profile',
  '/admin/users': 'User Management',
}

export default function AppLayout() {
  const { user } = useAuth()
  const location = useLocation()
  const title = PAGE_TITLES[location.pathname] || 'MedAssist AI'

  return (
    <div>
      <Sidebar />
      <div className="main-wrapper">
        <header className="topbar">
          <span className="topbar-title">{title}</span>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.85rem', color: 'var(--gray-600)' }}>
            <span style={{ width: 32, height: 32, borderRadius: '50%', background: 'var(--navy)', color: 'white', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', fontWeight: 600, fontSize: '0.9rem' }}>
              {user?.full_name?.[0]?.toUpperCase()}
            </span>
            {user?.full_name}
          </div>
        </header>
        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
