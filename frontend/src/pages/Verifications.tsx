import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../api'

interface VerificationRequest {
  id: string; instrument_id: string; trader_id: string; inspector_id: string | null
  status: string; notes: string | null; ocr_weight: number | null
  ocr_confidence: number | null; created_at: string
}
interface Instrument { id: string; instrument_type: string; serial_number: string }

const STATUS_COLORS: Record<string, string> = {
  requested:  '#1976d2',
  in_review:  '#f57c00',
  approved:   '#2e7d32',
  rejected:   '#c62828',
  expired:    '#757575',
}

const btn = (color = '#1a237e'): React.CSSProperties => ({
  padding: '8px 16px', background: color, color: 'white',
  border: 'none', borderRadius: 6, cursor: 'pointer', fontSize: 13, fontWeight: 600,
})

export default function Verifications() {
  const [reqs,        setReqs       ] = useState<VerificationRequest[]>([])
  const [instruments, setInstruments] = useState<Instrument[]>([])
  const [show,        setShow       ] = useState(false)
  const [selInst,     setSelInst    ] = useState('')
  const [notes,       setNotes      ] = useState('')
  const [msg,         setMsg        ] = useState('')
  const role = localStorage.getItem('role')
  const nav = useNavigate()

  const load = () => api.get('/verifications').then(r => setReqs(r.data)).catch(console.error)
  useEffect(() => {
    load()
    if (role === 'trader') {
      api.get('/instruments').then(r => setInstruments(r.data)).catch(console.error)
    }
  }, [role])

  const requestVerification = async () => {
    if (!selInst) { setMsg('Please select an instrument'); return }
    setMsg('')
    try {
      await api.post('/verifications', { instrument_id: selInst, notes })
      setShow(false); setSelInst(''); setNotes(''); load()
    } catch (err: unknown) {
      const e = err as { response?: { data?: { detail?: string } } }
      setMsg('❌ ' + (e.response?.data?.detail || 'Error'))
    }
  }

  return (
    <div style={{ padding: 40 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <h2 style={{ color: '#1a237e' }}>Verification Requests</h2>
        {role === 'trader' && (
          <button style={btn()} onClick={() => setShow(!show)}>
            {show ? 'Cancel' : '+ Request Verification'}
          </button>
        )}
      </div>

      {show && (
        <div style={{ background: 'white', padding: 28, borderRadius: 12, marginBottom: 24, boxShadow: '0 2px 12px rgba(0,0,0,0.08)' }}>
          <h3 style={{ color: '#1a237e', marginBottom: 16 }}>New Verification Request</h3>
          <label style={{ fontSize: 13, color: '#555' }}>Select Instrument *</label>
          <select
            style={{ width: '100%', padding: '10px 13px', margin: '5px 0 14px', border: '1px solid #ddd', borderRadius: 8 }}
            value={selInst} onChange={e => setSelInst(e.target.value)}
          >
            <option value="">— Choose an instrument —</option>
            {instruments.map(i => (
              <option key={i.id} value={i.id}>{i.instrument_type} — {i.serial_number}</option>
            ))}
          </select>
          <label style={{ fontSize: 13, color: '#555' }}>Notes (optional)</label>
          <textarea
            style={{ width: '100%', padding: '10px 13px', margin: '5px 0 14px', border: '1px solid #ddd', borderRadius: 8, height: 80, resize: 'vertical' }}
            placeholder="e.g. Annual verification per Legal Metrology Act"
            value={notes} onChange={e => setNotes(e.target.value)}
          />
          {msg && <p style={{ color: '#c62828', fontSize: 13, marginBottom: 10 }}>{msg}</p>}
          <button style={btn()} onClick={requestVerification}>Submit Request</button>
        </div>
      )}

      {reqs.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 60, color: '#888' }}>
          <div style={{ fontSize: 48, marginBottom: 12 }}>📋</div>
          <p>No verification requests yet.</p>
        </div>
      ) : (
        <div style={{ display: 'grid', gap: 12 }}>
          {reqs.map(r => (
            <div key={r.id} style={{
              background: 'white', padding: 20, borderRadius: 10,
              boxShadow: '0 1px 6px rgba(0,0,0,0.07)', border: '1px solid #f0f0f0',
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                  <span style={{
                    background: STATUS_COLORS[r.status] || '#666', color: 'white',
                    padding: '3px 12px', borderRadius: 12, fontSize: 12, fontWeight: 600,
                  }}>
                    {r.status.replace('_', ' ').toUpperCase()}
                  </span>
                  <span style={{ color: '#666', fontSize: 13 }}>
                    Request {r.id.slice(0, 8)}...
                  </span>
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                  {role === 'inspector' && r.status === 'requested' && (
                    <button style={btn('#f57c00')} onClick={() => nav(`/verifications/${r.id}/review`)}>
                      Review →
                    </button>
                  )}
                  {role === 'inspector' && r.status === 'in_review' && (
                    <button style={btn('#f57c00')} onClick={() => nav(`/verifications/${r.id}/review`)}>
                      Continue →
                    </button>
                  )}
                  {r.status === 'approved' && (
                    <a
                      href={`/api/certificates/verify/${r.id}`}
                      style={{ ...btn('#2e7d32'), display: 'inline-block', textDecoration: 'none' }}
                    >
                      View Certificate
                    </a>
                  )}
                </div>
              </div>
              <div style={{ color: '#888', fontSize: 12, marginTop: 10, display: 'flex', gap: 20 }}>
                <span>Requested: {new Date(r.created_at).toLocaleString('en-IN')}</span>
                {r.ocr_weight != null && <span>OCR weight: {r.ocr_weight} kg ({((r.ocr_confidence || 0) * 100).toFixed(0)}%)</span>}
                {r.notes && <span>Note: {r.notes.slice(0, 60)}</span>}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
