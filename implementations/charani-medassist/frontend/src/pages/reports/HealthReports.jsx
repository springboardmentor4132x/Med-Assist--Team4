import React, { useEffect, useState } from 'react'
import { reportApi } from '../../api/endpoints'
import { useToast } from '../../context/ToastContext'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import EmptyState from '../../components/common/EmptyState'

export default function HealthReports() {
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [downloading, setDownloading] = useState(null)
  const toast = useToast()

  const load = () => {
    setLoading(true)
    reportApi.list()
      .then(({ data }) => setReports(data))
      .catch(() => toast.error('Failed to load reports'))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  const handleGenerate = async () => {
    setGenerating(true)
    try {
      await reportApi.generate()
      toast.success('Report generated successfully!')
      load()
    } catch { toast.error('Report generation failed') }
    finally { setGenerating(false) }
  }

  const handleDownload = async (id, title) => {
    setDownloading(id)
    try {
      const { data } = await reportApi.downloadPdf(id)
      const url = URL.createObjectURL(new Blob([data], { type: 'application/pdf' }))
      const a = document.createElement('a')
      a.href = url
      a.download = `${title.replace(/[^a-zA-Z0-9]/g, '_')}.pdf`
      a.click()
      URL.revokeObjectURL(url)
      toast.success('PDF downloaded')
    } catch { toast.error('Download failed') }
    finally { setDownloading(null) }
  }

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
        <div>
          <h5 style={{ margin: 0, fontWeight: 600 }}>Health Reports</h5>
          <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--gray-600)' }}>Comprehensive health summaries in PDF format</p>
        </div>
        <button className="btn-teal" onClick={handleGenerate} disabled={generating}>
          {generating ? '⏳ Generating...' : '📄 Generate New Report'}
        </button>
      </div>

      {reports.length === 0 ? (
        <EmptyState icon="📄" title="No reports yet"
          message="Generate your first health report — it will include your medical history, risk assessments, and health summary."
          action={<button className="btn-teal" onClick={handleGenerate} disabled={generating}>{generating ? 'Generating...' : '📄 Generate Report'}</button>}
        />
      ) : (
        <div className="row g-3">
          {reports.map(r => (
            <div key={r.id} className="col-md-6 col-lg-4">
              <div className="card-panel" style={{ height: '100%' }}>
                <div className="card-panel-body">
                  <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.75rem', marginBottom: '0.75rem' }}>
                    <div style={{ width: 44, height: 44, background: 'var(--navy)', borderRadius: 10, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.3rem', flexShrink: 0 }}>📄</div>
                    <div style={{ flex: 1 }}>
                      <div style={{ fontWeight: 600, fontSize: '0.875rem', color: 'var(--navy)', marginBottom: 2 }}>Health Report</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--gray-600)' }}>
                        Generated {new Date(r.generated_at).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })}
                      </div>
                    </div>
                  </div>
                  <p style={{ fontSize: '0.8rem', color: 'var(--gray-700)', marginBottom: '1rem', minHeight: 36 }}>
                    {r.summary || 'Health summary report'}
                  </p>
                  <button
                    className="btn-navy w-100"
                    onClick={() => handleDownload(r.id, r.title)}
                    disabled={downloading === r.id}
                    style={{ borderRadius: 8, padding: '0.45rem' }}
                  >
                    {downloading === r.id ? '⏳ Downloading...' : '⬇️ Download PDF'}
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
