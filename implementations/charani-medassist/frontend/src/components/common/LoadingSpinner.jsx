import React from 'react'

export default function LoadingSpinner({ text = 'Loading...' }) {
  return (
    <div className="spinner-overlay">
      <div style={{ textAlign: 'center', color: 'var(--gray-600)' }}>
        <div className="spinner-border" style={{ color: 'var(--teal)' }} role="status" />
        <div style={{ marginTop: '0.75rem', fontSize: '0.875rem' }}>{text}</div>
      </div>
    </div>
  )
}
