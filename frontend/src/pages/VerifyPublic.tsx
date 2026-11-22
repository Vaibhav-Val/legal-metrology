import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import api from '../api'

interface VerifyResult {
  status: 'VALID' | 'EXPIRED' | 'TAMPERED' | 'REVOKED' | 'NOT_FOUND' | 'ERROR'
  cert_id?: string
  instrument?: {
    instrument_type: string; owner_name: string; shop_name: string
    serial_number: string; manufacturer: string; location: string
  }
  measured_weight_kg?: number
  issued_at?: string
  expires_at?: string
  inspector_id?: string
  seal?: { score: number; passed: boolean }
  detail?: string
}

const STATUS_CONFIG = {
  VALID:     { bg: '#e8f5e9', border: '#4caf50', icon: '✅', title: 'VALID CERTIFICATE' },
  EXPIRED:   { bg: '#fff3e0', border: '#ff9800', icon: '⏰', title: 'EXPIRED' },
  TAMPERED:  { bg: '#ffebee', border: '#f44336', icon: '⚠️', title: 'TAMPERED / INVALID' },
  REVOKED:   { bg: '#ffebee', border: '#f44336', icon: '🚫', title: 'REVOKED' },
  NOT_FOUND: { bg: '#ffebee', border: '#f44336', icon: '❌', title: 'NOT FOUND' },
  ERROR:     { bg: '#fff3e0', border: '#ff9800', icon: '⚙️', title: 'ERROR' },
}

export default function VerifyPublic() {
  const { id } = useParams<{ id: string }>()
  const [result, setResult] = useState<VerifyResult | null>(null)

  useEffect(() => {
    if (!id) return
    api.get(`/certificates/verify/${id}`)
      .then(r => setResult(r.data))
      .catch(() => setResult({ status: 'NOT_FOUND', detail: 'Certificate not found.' }))
  }, [id])

  const cfg = result ? (STATUS_CONFIG[result.status] || STATUS_CONFIG.ERROR) : null

  return (
    <div style={{
      minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: '#f0f2f5', padding: 24,
    }}>
      <div style={{ maxWidth: 580, width: '100%' }}>
        {/* Header */}
        <div style={{ textAlign: 'center', marginBottom: 24 }}>
          <div style={{ fontSize: 48 }}>🏛️</div>
          <h1 style={{ color: '#1a237e', fontSize: 24, marginTop: 8 }}>LegalMetro Verify</h1>
          <p style={{ color: '#888', fontSize: 13 }}>Department of Legal Metrology, Government of India</p>
        </div>

        {/* Result card */}
        {!result ? (
          <div style={{ background: 'white', borderRadius: 16, padding: 40, textAlign: 'center', boxShadow: '0 2px 16px rgba(0,0,0,0.1)' }}>
            <p style={{ color: '#888' }}>⏳ Verifying certificate...</p>
          </div>
        ) : (
          <div style={{
            background: cfg!.bg, border: `2px solid ${cfg!.border}`,
            borderRadius: 16, padding: 32, boxShadow: '0 4px 20px rgba(0,0,0,0.08)',
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 20 }}>
              <span style={{ fontSize: 32 }}>{cfg!.icon}</span>
              <h2 style={{ fontSize: 22, color: '#1a237e' }}>{cfg!.title}</h2>
            </div>

            {result.status === 'VALID' && result.instrument && (
              <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                <tbody>
                  {[
                    ['Certificate ID',   id],
                    ['Instrument Type',  result.instrument.instrument_type],
                    ['Owner / Trader',   result.instrument.owner_name],
                    ['Shop / Firm',      result.instrument.shop_name],
                    ['Serial Number',    result.instrument.serial_number],
                    ['Manufacturer',     result.instrument.manufacturer],
                    ['Location',         result.instrument.location],
                    ['Measured Weight',  `${result.measured_weight_kg} kg`],
                    ['Seal Check',       result.seal?.passed ? '✅ PASSED' : '❌ FAILED'],
                    ['Issued',           result.issued_at?.split('T')[0]],
                    ['Expires',          result.expires_at?.split('T')[0]],
                  ].map(([label, value]) => (
                    <tr key={label as string} style={{ borderBottom: '1px solid rgba(0,0,0,0.06)' }}>
                      <td style={{ padding: '10px 0', fontSize: 13, color: '#666', width: 150 }}>{label}</td>
                      <td style={{ padding: '10px 0', fontSize: 14, fontWeight: 500 }}>{value}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}

            {result.status !== 'VALID' && result.detail && (
              <p style={{ color: '#555', fontSize: 15 }}>{result.detail}</p>
            )}
          </div>
        )}

        <p style={{ textAlign: 'center', marginTop: 20, fontSize: 12, color: '#aaa' }}>
          Secured with Ed25519 digital signature • LegalMetro Verify v1.0
        </p>
      </div>
    </div>
  )
}
