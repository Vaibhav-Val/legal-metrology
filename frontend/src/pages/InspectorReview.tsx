import { useEffect, useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import api from '../api'

interface VerificationRequest {
  id: string; status: string; ocr_weight: number | null; ocr_confidence: number | null
  manual_weight: number | null; seal_match_score: number | null; seal_pass: boolean | null
}
interface UploadResult {
  ocr_weight: number | null; ocr_confidence: number; ocr_raw_text: string
  needs_manual: boolean; seal_match_score: number; seal_pass: boolean; seal_method: string
}

const btn = (color = '#1a237e', disabled = false): React.CSSProperties => ({
  padding: '11px 24px', background: disabled ? '#ccc' : color, color: 'white',
  border: 'none', borderRadius: 8, cursor: disabled ? 'not-allowed' : 'pointer',
  fontSize: 15, fontWeight: 600,
})

const card: React.CSSProperties = {
  background: 'white', padding: 28, borderRadius: 12,
  boxShadow: '0 2px 12px rgba(0,0,0,0.08)', marginBottom: 20,
}

export default function InspectorReview() {
  const { id } = useParams<{ id: string }>()
  const nav = useNavigate()
  const [req,         setReq        ] = useState<VerificationRequest | null>(null)
  const [displayFile, setDisplayFile] = useState<File | null>(null)
  const [sealFile,    setSealFile   ] = useState<File | null>(null)
  const [ocrResult,   setOcrResult  ] = useState<UploadResult | null>(null)
  const [manualWeight,setManualWeight] = useState('')
  const [uploading,   setUploading  ] = useState(false)
  const [submitting,  setSubmitting ] = useState(false)
  const [err,         setErr        ] = useState('')

  useEffect(() => {
    if (!id) return
    api.get(`/verifications/${id}`).then(r => setReq(r.data)).catch(console.error)
  }, [id])

  const upload = async () => {
    if (!displayFile || !sealFile) { setErr('Please select both display and seal images'); return }
    setErr(''); setUploading(true)
    try {
      const fd = new FormData()
      fd.append('display_image', displayFile)
      fd.append('seal_image',    sealFile)
      const r = await api.post(`/verifications/${id}/upload`, fd)
      setOcrResult(r.data)
      setReq(prev => prev ? { ...prev, ...r.data } : null)
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } } }
      setErr('Upload failed: ' + (err.response?.data?.detail || 'Unknown error'))
    } finally {
      setUploading(false)
    }
  }

  const decide = async (approve: boolean) => {
    setErr(''); setSubmitting(true)
    try {
      await api.post(`/verifications/${id}/review`, {
        approve,
        manual_weight: manualWeight ? parseFloat(manualWeight) : undefined,
        notes: approve ? 'Approved by inspector' : 'Rejected by inspector',
      })
      nav('/verifications')
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } } }
      setErr(err.response?.data?.detail || 'Error')
    } finally {
      setSubmitting(false)
    }
  }

  if (!req) return <div style={{ padding: 40 }}>Loading...</div>

  const lowConf = (ocrResult?.ocr_confidence ?? 0) < 0.6 || ocrResult?.needs_manual

  return (
    <div style={{ padding: 40, maxWidth: 760, margin: '0 auto' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 28 }}>
        <button onClick={() => nav('/verifications')} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: 20 }}>←</button>
        <h2 style={{ color: '#1a237e' }}>Inspector Review</h2>
        <span style={{
          background: '#f57c00', color: 'white', padding: '3px 12px', borderRadius: 12, fontSize: 12,
        }}>Request {id?.slice(0, 8)}...</span>
      </div>

      {/* Step 1: Upload */}
      <div style={card}>
        <h3 style={{ color: '#1a237e', marginBottom: 20 }}>Step 1: Upload Photos</h3>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 20 }}>
          <div>
            <label style={{ display: 'block', fontSize: 13, color: '#555', marginBottom: 6 }}>
              📺 Scale Display Photo *
            </label>
            <input type="file" accept="image/*" onChange={e => setDisplayFile(e.target.files?.[0] || null)} />
          </div>
          <div>
            <label style={{ display: 'block', fontSize: 13, color: '#555', marginBottom: 6 }}>
              🔵 Seal Photo *
            </label>
            <input type="file" accept="image/*" onChange={e => setSealFile(e.target.files?.[0] || null)} />
          </div>
        </div>
        {err && <p style={{ color: '#c62828', fontSize: 13, marginBottom: 12 }}>⚠️ {err}</p>}
        <button style={btn('#1a237e', uploading)} onClick={upload} disabled={uploading}>
          {uploading ? '⏳ Running OCR...' : '🔍 Upload & Analyze'}
        </button>
      </div>

      {/* Step 2: OCR Results */}
      {ocrResult && (
        <div style={card}>
          <h3 style={{ color: '#1a237e', marginBottom: 16 }}>Step 2: OCR & Seal Results</h3>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 16 }}>
            <div style={{ background: '#f5f5f5', padding: 16, borderRadius: 8 }}>
              <div style={{ fontSize: 12, color: '#888', marginBottom: 4 }}>Detected Weight</div>
              <div style={{ fontSize: 24, fontWeight: 'bold', color: '#1a237e' }}>
                {ocrResult.ocr_weight != null ? `${ocrResult.ocr_weight} kg` : '—'}
              </div>
              <div style={{ fontSize: 12, color: '#888', marginTop: 4 }}>
                Confidence: {(ocrResult.ocr_confidence * 100).toFixed(1)}%
              </div>
              <div style={{ fontSize: 11, color: '#aaa', marginTop: 2, fontFamily: 'monospace' }}>
                "{ocrResult.ocr_raw_text.slice(0, 60)}"
              </div>
            </div>
            <div style={{ background: '#f5f5f5', padding: 16, borderRadius: 8 }}>
              <div style={{ fontSize: 12, color: '#888', marginBottom: 4 }}>Seal Check ({ocrResult.seal_method})</div>
              <div style={{ fontSize: 24, fontWeight: 'bold', color: ocrResult.seal_pass ? '#2e7d32' : '#c62828' }}>
                {ocrResult.seal_pass ? '✅ PASS' : '❌ FAIL'}
              </div>
              <div style={{ fontSize: 12, color: '#888', marginTop: 4 }}>
                Match score: {(ocrResult.seal_match_score * 100).toFixed(1)}%
              </div>
            </div>
          </div>

          {lowConf && (
            <div style={{ background: '#fff3e0', border: '1px solid #ff9800', borderRadius: 8, padding: 16 }}>
              <p style={{ color: '#e65100', marginBottom: 10, fontSize: 14 }}>
                ⚠️ OCR confidence is low ({(ocrResult.ocr_confidence * 100).toFixed(0)}%).
                Please enter or confirm the weight manually:
              </p>
              <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                <input
                  type="number" step="0.001" min="0"
                  style={{ padding: '10px 13px', border: '1px solid #ddd', borderRadius: 8, fontSize: 15, width: 180 }}
                  placeholder="Weight in kg"
                  value={manualWeight}
                  onChange={e => setManualWeight(e.target.value)}
                />
                <span style={{ color: '#888', fontSize: 13 }}>kg</span>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Step 3: Decision */}
      {ocrResult && (
        <div style={card}>
          <h3 style={{ color: '#1a237e', marginBottom: 16 }}>Step 3: Decision</h3>
          {lowConf && !manualWeight && (
            <p style={{ color: '#c62828', fontSize: 13, marginBottom: 12 }}>
              ⚠️ Please enter manual weight before approving.
            </p>
          )}
          <div style={{ display: 'flex', gap: 16 }}>
            <button
              style={btn('#2e7d32', submitting || (lowConf && !manualWeight))}
              onClick={() => decide(true)}
              disabled={submitting || (lowConf && !manualWeight)}
            >
              ✅ Approve & Issue Certificate
            </button>
            <button
              style={btn('#c62828', submitting)}
              onClick={() => decide(false)}
              disabled={submitting}
            >
              ❌ Reject
            </button>
          </div>
          {submitting && <p style={{ color: '#888', marginTop: 12, fontSize: 13 }}>Processing...</p>}
        </div>
      )}
    </div>
  )
}
