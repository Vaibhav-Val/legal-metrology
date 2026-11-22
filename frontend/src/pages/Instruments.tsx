import { useEffect, useState } from 'react'
import api from '../api'

interface Instrument {
  id: string; owner_name: string; shop_name: string; instrument_type: string
  capacity: string; serial_number: string; manufacturer: string; location: string
  registered_at: string
}

type FormData = Omit<Instrument, 'id' | 'registered_at'>
const EMPTY: FormData = {
  owner_name: '', shop_name: '', instrument_type: '', capacity: '',
  serial_number: '', manufacturer: '', location: '',
}

const inp: React.CSSProperties = {
  width: '100%', padding: '10px 13px', margin: '5px 0 14px',
  border: '1px solid #ddd', borderRadius: 8, fontSize: 14,
}
const btn: React.CSSProperties = {
  padding: '10px 20px', background: '#1a237e', color: 'white',
  border: 'none', borderRadius: 8, cursor: 'pointer', fontSize: 14, fontWeight: 600,
}

const FIELDS: { key: keyof FormData; label: string; placeholder: string }[] = [
  { key: 'owner_name',      label: 'Owner Name',      placeholder: 'Full name of the trader' },
  { key: 'shop_name',       label: 'Shop / Firm Name', placeholder: 'Business name' },
  { key: 'instrument_type', label: 'Instrument Type',  placeholder: 'e.g. Platform Scale' },
  { key: 'capacity',        label: 'Capacity',         placeholder: 'e.g. 100 kg' },
  { key: 'serial_number',   label: 'Serial Number',    placeholder: 'Unique serial on the instrument' },
  { key: 'manufacturer',    label: 'Manufacturer',     placeholder: 'e.g. Essae Teraoka' },
  { key: 'location',        label: 'Location',         placeholder: 'City, State' },
]

export default function Instruments() {
  const [instruments, setInstruments] = useState<Instrument[]>([])
  const [form,  setForm ] = useState<FormData>(EMPTY)
  const [show,  setShow ] = useState(false)
  const [msg,   setMsg  ] = useState('')
  const [loading, setLoading] = useState(false)

  const load = () => api.get('/instruments').then(r => setInstruments(r.data)).catch(console.error)
  useEffect(() => { load() }, [])

  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setMsg(''); setLoading(true)
    try {
      await api.post('/instruments', form)
      setMsg('✅ Instrument registered successfully!')
      setShow(false); setForm(EMPTY); load()
    } catch (err: unknown) {
      const e = err as { response?: { data?: { detail?: string } } }
      setMsg('❌ ' + (e.response?.data?.detail || 'Registration failed'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ padding: 40 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <h2 style={{ color: '#1a237e' }}>My Instruments</h2>
        <button style={btn} onClick={() => setShow(!show)}>
          {show ? 'Cancel' : '+ Register Instrument'}
        </button>
      </div>

      {msg && (
        <div style={{
          padding: 12, borderRadius: 8, marginBottom: 20,
          background: msg.startsWith('✅') ? '#e8f5e9' : '#ffebee',
          color: msg.startsWith('✅') ? '#2e7d32' : '#c62828',
        }}>{msg}</div>
      )}

      {show && (
        <div style={{
          background: 'white', padding: 32, borderRadius: 12,
          boxShadow: '0 2px 12px rgba(0,0,0,0.08)', marginBottom: 28,
        }}>
          <h3 style={{ color: '#1a237e', marginBottom: 20 }}>Register New Instrument</h3>
          <form onSubmit={submit} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0 20px' }}>
            {FIELDS.map(f => (
              <div key={f.key} style={f.key === 'location' ? { gridColumn: '1 / -1' } : {}}>
                <label style={{ fontSize: 13, color: '#555' }}>{f.label} *</label>
                <input
                  style={inp} placeholder={f.placeholder}
                  value={form[f.key]}
                  onChange={e => setForm({ ...form, [f.key]: e.target.value })}
                  required
                />
              </div>
            ))}
            <div style={{ gridColumn: '1 / -1' }}>
              <button style={btn} type="submit" disabled={loading}>
                {loading ? 'Registering...' : 'Register Instrument'}
              </button>
            </div>
          </form>
        </div>
      )}

      {instruments.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 60, color: '#888' }}>
          <div style={{ fontSize: 48, marginBottom: 12 }}>⚖️</div>
          <p>No instruments registered yet.</p>
          <p style={{ fontSize: 13, marginTop: 4 }}>Click "Register Instrument" above to get started.</p>
        </div>
      ) : (
        <div style={{ display: 'grid', gap: 12 }}>
          {instruments.map(i => (
            <div key={i.id} style={{
              background: 'white', padding: 20, borderRadius: 10,
              boxShadow: '0 1px 6px rgba(0,0,0,0.07)', border: '1px solid #f0f0f0',
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <span style={{ fontWeight: 600, fontSize: 16, color: '#1a237e' }}>
                    {i.instrument_type}
                  </span>
                  <span style={{
                    marginLeft: 12, background: '#e8eaf6', color: '#3949ab',
                    padding: '2px 10px', borderRadius: 12, fontSize: 12,
                  }}>
                    {i.capacity}
                  </span>
                </div>
                <span style={{ color: '#888', fontSize: 12 }}>
                  SN: {i.serial_number}
                </span>
              </div>
              <div style={{ color: '#555', fontSize: 13, marginTop: 8 }}>
                <span>🏪 {i.shop_name}</span>
                <span style={{ marginLeft: 16 }}>🏭 {i.manufacturer}</span>
                <span style={{ marginLeft: 16 }}>📍 {i.location}</span>
              </div>
              <div style={{ color: '#aaa', fontSize: 11, marginTop: 6 }}>
                Registered: {new Date(i.registered_at).toLocaleDateString('en-IN')}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
