import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import api from '../api'

const styles = {
  page: {
    minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center',
    background: 'linear-gradient(135deg, #1a237e 0%, #283593 50%, #3949ab 100%)',
  } as React.CSSProperties,
  card: {
    maxWidth: 420, width: '90%', background: 'white',
    padding: 40, borderRadius: 16, boxShadow: '0 8px 32px rgba(0,0,0,0.3)',
  } as React.CSSProperties,
  inp: {
    width: '100%', padding: '11px 14px', margin: '6px 0 16px',
    border: '1px solid #ddd', borderRadius: 8, fontSize: 15, outline: 'none',
  } as React.CSSProperties,
  btn: {
    width: '100%', padding: 13, background: '#1a237e', color: 'white',
    border: 'none', borderRadius: 8, fontSize: 16, cursor: 'pointer', fontWeight: 600,
  } as React.CSSProperties,
}

export default function Login() {
  const [form, setForm] = useState({ username: '', password: '' })
  const [err,  setErr ] = useState('')
  const [loading, setLoading] = useState(false)
  const nav = useNavigate()

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setErr('')
    setLoading(true)
    try {
      const r = await api.post('/auth/token',
        new URLSearchParams({ username: form.username, password: form.password }),
        { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } },
      )
      localStorage.setItem('token',   r.data.access_token)
      localStorage.setItem('role',    r.data.role)
      localStorage.setItem('user_id', r.data.user_id)
      nav('/dashboard')
    } catch {
      setErr('Invalid username or password')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={styles.page}>
      <div style={styles.card}>
        <div style={{ textAlign: 'center', marginBottom: 32 }}>
          <div style={{ fontSize: 48, marginBottom: 8 }}>🏛️</div>
          <h2 style={{ color: '#1a237e', fontSize: 24 }}>LegalMetro Verify</h2>
          <p style={{ color: '#888', fontSize: 13, marginTop: 4 }}>
            Department of Legal Metrology, India
          </p>
        </div>
        <form onSubmit={submit}>
          <label style={{ color: '#555', fontSize: 13 }}>Username</label>
          <input
            style={styles.inp} placeholder="e.g. trader1" value={form.username}
            onChange={e => setForm({ ...form, username: e.target.value })}
            required autoFocus
          />
          <label style={{ color: '#555', fontSize: 13 }}>Password</label>
          <input
            style={styles.inp} placeholder="••••••••" type="password" value={form.password}
            onChange={e => setForm({ ...form, password: e.target.value })}
            required
          />
          {err && <p style={{ color: '#c62828', fontSize: 13, marginBottom: 12 }}>⚠️ {err}</p>}
          <button style={styles.btn} type="submit" disabled={loading}>
            {loading ? 'Logging in...' : 'Login'}
          </button>
        </form>
        <p style={{ marginTop: 20, textAlign: 'center', fontSize: 14, color: '#666' }}>
          No account?{' '}
          <Link to="/register" style={{ color: '#1a237e', fontWeight: 600 }}>Register here</Link>
        </p>
        <div style={{ marginTop: 24, padding: 12, background: '#f5f5f5', borderRadius: 8, fontSize: 12, color: '#777' }}>
          <strong>Demo credentials:</strong><br />
          Trader: <code>trader1 / Trade@123</code><br />
          Inspector: <code>inspector1 / Inspect@123</code><br />
          Admin: <code>admin1 / Admin@123</code>
        </div>
      </div>
    </div>
  )
}
