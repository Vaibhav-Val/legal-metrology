import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import api from '../api'

const inp: React.CSSProperties = {
  width: '100%', padding: '10px 13px', margin: '5px 0 14px',
  border: '1px solid #ddd', borderRadius: 8, fontSize: 14,
}
const btn: React.CSSProperties = {
  width: '100%', padding: 12, background: '#1a237e', color: 'white',
  border: 'none', borderRadius: 8, fontSize: 16, cursor: 'pointer', fontWeight: 600,
}

export default function Register() {
  const [form, setForm] = useState({
    username: '', email: '', password: '', full_name: '', role: 'trader',
  })
  const [msg,     setMsg    ] = useState('')
  const [loading, setLoading] = useState(false)
  const nav = useNavigate()

  const change = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm({ ...form, [k]: e.target.value })

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setMsg('')
    setLoading(true)
    try {
      await api.post('/auth/register', form)
      setMsg('✅ Account created! Redirecting to login...')
      setTimeout(() => nav('/login'), 1800)
    } catch (err: unknown) {
      const e = err as { response?: { data?: { detail?: string } } }
      setMsg('❌ ' + (e.response?.data?.detail || 'Registration failed'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{
      minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: 'linear-gradient(135deg, #1a237e, #3949ab)',
    }}>
      <div style={{
        maxWidth: 440, width: '90%', background: 'white',
        padding: 40, borderRadius: 16, boxShadow: '0 8px 32px rgba(0,0,0,0.3)',
      }}>
        <h2 style={{ color: '#1a237e', marginBottom: 24 }}>Create Account</h2>
        <form onSubmit={submit}>
          {[
            { key: 'full_name', label: 'Full Name', type: 'text', placeholder: 'Your full name' },
            { key: 'username',  label: 'Username',  type: 'text', placeholder: 'Choose a username' },
            { key: 'email',     label: 'Email',     type: 'email', placeholder: 'your@email.com' },
            { key: 'password',  label: 'Password',  type: 'password', placeholder: 'Min 8 chars' },
          ].map(f => (
            <div key={f.key}>
              <label style={{ fontSize: 13, color: '#555' }}>{f.label}</label>
              <input
                style={inp} type={f.type} placeholder={f.placeholder}
                value={form[f.key as keyof typeof form]}
                onChange={change(f.key)} required={f.key !== 'full_name'}
              />
            </div>
          ))}
          <label style={{ fontSize: 13, color: '#555' }}>Role</label>
          <select style={{ ...inp, cursor: 'pointer' }} value={form.role} onChange={change('role')}>
            <option value="trader">Trader</option>
            <option value="inspector">Inspector</option>
          </select>

          {msg && (
            <p style={{ color: msg.startsWith('✅') ? '#2e7d32' : '#c62828', fontSize: 13, marginBottom: 12 }}>
              {msg}
            </p>
          )}
          <button style={btn} type="submit" disabled={loading}>
            {loading ? 'Creating account...' : 'Register'}
          </button>
        </form>
        <p style={{ marginTop: 16, textAlign: 'center', fontSize: 14, color: '#666' }}>
          Already have an account?{' '}
          <Link to="/login" style={{ color: '#1a237e', fontWeight: 600 }}>Login</Link>
        </p>
      </div>
    </div>
  )
}
