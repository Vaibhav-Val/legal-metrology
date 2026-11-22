import { useEffect, useState } from 'react'
import api from '../api'

interface Stats {
  total_instruments:   number
  total_verified:      number
  expiring_in_30_days: number
  total_rejected:      number
  expiry_alerts:       Array<{ cert_id: string; serial_number: string; owner_name: string; expires_at: string }>
}

const statCard = (value: number, label: string, color: string) => (
  <div style={{
    background: 'white', borderRadius: 12, padding: 24, textAlign: 'center',
    boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
  }}>
    <div style={{ fontSize: 42, fontWeight: 'bold', color }}>{value}</div>
    <div style={{ fontSize: 14, color: '#666', marginTop: 4 }}>{label}</div>
  </div>
)

export default function Dashboard() {
  const [stats, setStats] = useState<Stats | null>(null)
  const role = localStorage.getItem('role')
  const name = localStorage.getItem('user_id')

  useEffect(() => {
    if (role === 'admin') {
      api.get('/admin/dashboard').then(r => setStats(r.data)).catch(console.error)
    }
  }, [role])

  if (role !== 'admin') {
    return (
      <div style={{ padding: 40 }}>
        <h2 style={{ color: '#1a237e', marginBottom: 12 }}>Welcome to LegalMetro Verify 🏛️</h2>
        <p style={{ color: '#666', maxWidth: 500 }}>
          Use the navigation above to manage your instruments and verification requests.
          Your digitally signed certificate will appear here once approved by an inspector.
        </p>
        <div style={{
          marginTop: 32, display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px,1fr))',
          gap: 16, maxWidth: 700,
        }}>
          {[
            { label: '📋 My Instruments', href: '/instruments', desc: 'Register & manage weighing instruments' },
            { label: '🔍 Verifications',  href: '/verifications', desc: 'Request and track verification status' },
          ].map(c => (
            <a key={c.href} href={c.href} style={{
              background: 'white', padding: 24, borderRadius: 12,
              boxShadow: '0 2px 8px rgba(0,0,0,0.08)', display: 'block',
              border: '1px solid #e0e0e0', cursor: 'pointer',
            }}>
              <div style={{ fontSize: 18, fontWeight: 600, color: '#1a237e', marginBottom: 6 }}>{c.label}</div>
              <div style={{ fontSize: 13, color: '#888' }}>{c.desc}</div>
            </a>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div style={{ padding: 40 }}>
      <h2 style={{ color: '#1a237e', marginBottom: 24 }}>Admin Dashboard</h2>
      {!stats ? (
        <p style={{ color: '#888' }}>Loading statistics...</p>
      ) : (
        <>
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(4, 1fr)',
            gap: 16, marginBottom: 32,
          }}>
            {statCard(stats.total_instruments,   'Total Instruments',   '#1a237e')}
            {statCard(stats.total_verified,      'Verified',            '#2e7d32')}
            {statCard(stats.expiring_in_30_days, 'Expiring ≤ 30 days', '#e65100')}
            {statCard(stats.total_rejected,      'Rejected',            '#c62828')}
          </div>

          {stats.expiry_alerts.length > 0 && (
            <div style={{ background: '#fff3e0', borderRadius: 12, padding: 24 }}>
              <h3 style={{ color: '#e65100', marginBottom: 16 }}>⚠️ Expiry Alerts</h3>
              <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                <thead>
                  <tr style={{ background: '#ffe0b2' }}>
                    {['Serial No.', 'Owner', 'Expires'].map(h => (
                      <th key={h} style={{ padding: '8px 12px', textAlign: 'left', fontSize: 13 }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {stats.expiry_alerts.map(a => (
                    <tr key={a.cert_id} style={{ borderBottom: '1px solid #ffe0b2' }}>
                      <td style={{ padding: '8px 12px', fontSize: 13 }}>{a.serial_number}</td>
                      <td style={{ padding: '8px 12px', fontSize: 13 }}>{a.owner_name}</td>
                      <td style={{ padding: '8px 12px', fontSize: 13 }}>
                        {new Date(a.expires_at).toLocaleDateString('en-IN')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {stats.expiry_alerts.length === 0 && (
            <div style={{ background: '#e8f5e9', borderRadius: 12, padding: 20, color: '#2e7d32' }}>
              ✅ No certificates expiring in the next 30 days.
            </div>
          )}
        </>
      )}
    </div>
  )
}
