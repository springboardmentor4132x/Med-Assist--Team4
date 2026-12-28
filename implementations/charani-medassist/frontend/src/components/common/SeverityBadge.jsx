import React from 'react'

export default function SeverityBadge({ severity }) {
  const s = (severity || '').toLowerCase()
  return (
    <span className={`severity-badge badge-${s}`}>
      {s === 'critical' && '🚨 '}
      {s === 'high' && '⚠️ '}
      {s === 'moderate' && '⚡ '}
      {s === 'low' && '✅ '}
      {severity || 'Unknown'}
    </span>
  )
}
