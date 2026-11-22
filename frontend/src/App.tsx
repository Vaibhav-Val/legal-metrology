import { BrowserRouter, Routes, Route, Navigate, Link, useNavigate } from 'react-router-dom'
import Login from './pages/Login'
import Register from './pages/Register'
import Dashboard from './pages/Dashboard'
import Instruments from './pages/Instruments'
import Verifications from './pages/Verifications'
import VerifyPublic from './pages/VerifyPublic'
import InspectorReview from './pages/InspectorReview'

// ── Navbar ────────────────────────────────────────────────────────────────────
function Navbar() {
  const navigate = useNavigate()
  const role = localStorage.getItem('role')

  const logout = () => {
    localStorage.clear()
    navigate('/login')
  }

  return (
    <nav style={{
      background: '#1a237e', color: 'white', padding: '0 24px',
      display: 'flex', alignItems: 'center', gap: 24, height: 56,
      boxShadow: '0 2px 8px rgba(0,0,0,0.3)',
    }}>
      <span style={{ fontWeight: 'bold', fontSize: 18, marginRight: 8 }}>
        🏛️ LegalMetro Verify
      </span>
      <NavLink to="/dashboard">Dashboard</NavLink>
      {role !== 'inspector' && <NavLink to="/instruments">Instruments</NavLink>}
      <NavLink to="/verifications">Verifications</NavLink>
      <span style={{ marginLeft: 'auto', cursor: 'pointer', opacity: 0.8, fontSize: 14 }}
            onClick={logout}>
        Logout →
      </span>
    </nav>
  )
}

function NavLink({ to, children }: { to: string; children: React.ReactNode }) {
  return (
    <Link to={to} style={{ color: 'rgba(255,255,255,0.85)', fontSize: 14 }}>
      {children}
    </Link>
  )
}

// ── Private route guard ───────────────────────────────────────────────────────
function PrivateRoute({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem('token')
  if (!token) return <Navigate to="/login" />
  return (
    <>
      <Navbar />
      <div style={{ minHeight: 'calc(100vh - 56px)' }}>{children}</div>
    </>
  )
}

// ── App ───────────────────────────────────────────────────────────────────────
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login"    element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/verify/:id" element={<VerifyPublic />} />

        <Route path="/dashboard" element={
          <PrivateRoute><Dashboard /></PrivateRoute>
        } />
        <Route path="/instruments" element={
          <PrivateRoute><Instruments /></PrivateRoute>
        } />
        <Route path="/verifications" element={
          <PrivateRoute><Verifications /></PrivateRoute>
        } />
        <Route path="/verifications/:id/review" element={
          <PrivateRoute><InspectorReview /></PrivateRoute>
        } />
        <Route path="*" element={<Navigate to="/dashboard" />} />
      </Routes>
    </BrowserRouter>
  )
}
