import React from 'react'

export default function EmptyState({ icon = '📭', title = 'Nothing here yet', message = '', action }) {
  return (
    <div className="empty-state">
      <div className="empty-icon">{icon}</div>
      <h5 style={{ color: 'var(--gray-700)', marginBottom: '0.5rem' }}>{title}</h5>
      {message && <p style={{ fontSize: '0.875rem', maxWidth: 320, margin: '0 auto 1rem' }}>{message}</p>}
      {action}
    </div>
  )
}
