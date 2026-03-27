import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { uploadFiles } from '../services/api'

const TAGS = [
  { icon:'⚙', label:'Maintenance' },
  { icon:'🚛', label:'Engin' },
  { icon:'🏭', label:'Usine' },
  { icon:'⚡', label:'Industrie' },
]

export default function FilesPage() {
  const navigate = useNavigate()
  const [files, setFiles]       = useState([])
  const [results, setResults]   = useState([])
  const [loading, setLoading]   = useState(false)
  const [error, setError]       = useState(null)
  const [uploaded, setUploaded] = useState(false)
  const [drag, setDrag]         = useState(false)
  const [activeTag, setActiveTag] = useState('Engin')

  function handleFileChange(e) {
    setFiles(Array.from(e.target.files)); setResults([]); setUploaded(false); setError(null)
  }
  function handleDrop(e) {
    e.preventDefault(); setDrag(false)
    const chosen = Array.from(e.dataTransfer.files).filter(f => f.name.match(/\.xlsx?$/i))
    if (chosen.length) { setFiles(chosen); setResults([]); setUploaded(false); setError(null) }
  }
  async function handleUpload() {
    if (!files.length) { setError('Sélectionnez au moins un fichier .xlsx'); return }
    setLoading(true); setError(null)
    try { const data = await uploadFiles(files); setResults(data.files); setUploaded(true) }
    catch { setError('Erreur de connexion — vérifiez que le backend est démarré.') }
    finally { setLoading(false) }
  }

  return (
    <div className="page">
      {/* Tags */}
      <div style={{ display:'flex', gap:10, marginBottom:36 }}>
        {TAGS.map(t => (
          <button key={t.label} onClick={() => setActiveTag(t.label)} className="badge"
            style={{ background: activeTag===t.label ? 'rgba(34,197,94,0.18)' : 'rgba(255,255,255,0.04)', color: activeTag===t.label ? '#22c55e' : 'rgba(240,255,244,0.55)', border:`1px solid ${activeTag===t.label ? 'rgba(34,197,94,0.4)' : 'rgba(255,255,255,0.07)'}`, padding:'10px 20px', fontSize:14, fontWeight:700, borderRadius:10 }}>
            {t.icon} {t.label}
          </button>
        ))}
      </div>

      {/* Title */}
      <h1 className="page-title">
        Fichiers Capteurs
        <span style={{ background:'rgba(34,197,94,0.15)', border:'1px solid rgba(34,197,94,0.3)', color:'#22c55e', borderRadius:99, padding:'6px 16px', fontSize:14, fontWeight:700, letterSpacing:'1px' }}>MAINTENANCE 4.0</span>
      </h1>
      <p className="page-subtitle">Importez vos fichiers Excel de paramètres pour détecter les défauts et visualiser les données</p>

      {error && <div style={{ background:'rgba(239,68,68,0.1)', border:'1px solid rgba(239,68,68,0.3)', borderRadius:10, padding:'12px 18px', color:'#fca5a5', fontSize:13, marginBottom:24 }}>{error}</div>}

      {/* Main grid */}
      <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:20 }}>
        {/* Left: machine image */}
        <div className="card" style={{ padding:32, display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', minHeight:320, background:'linear-gradient(135deg, rgba(34,197,94,0.06), rgba(6,21,16,0.9))' }}>
          <img src="/chargeuse994F.png" alt="CAT 994F"
            style={{ width:'90%', maxWidth:380, filter:'drop-shadow(0 8px 32px rgba(34,197,94,0.25)) drop-shadow(0 0 2px rgba(0,0,0,0.8))', animation:'float 4s ease-in-out infinite' }} />
          <div style={{ marginTop:20, textAlign:'center' }}>
            <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:22, fontWeight:900, color:'#f0fff4' }}>CHARGEUSE CAT 994F</div>
            <div style={{ fontSize:12, color:'rgba(240,255,244,0.45)', marginTop:4 }}>Engin minier — OCP Mines de phosphates</div>
          </div>
        </div>

        {/* Right: drop zone */}
        <label className="card"
          onDragOver={e=>{e.preventDefault();setDrag(true)}}
          onDragLeave={()=>setDrag(false)}
          onDrop={handleDrop}
          style={{ display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', minHeight:320, cursor:'pointer', padding:32, border: drag ? '1.5px dashed #22c55e' : '1.5px dashed rgba(34,197,94,0.25)', background: drag ? 'rgba(34,197,94,0.06)' : 'var(--bg-card)', transition:'all 0.2s', gap:16 }}>
          <input type="file" multiple accept=".xlsx,.xls" onChange={handleFileChange} style={{display:'none'}} />
          <div style={{ fontSize:52 }}>📁</div>
          <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:26, fontWeight:900, color: drag ? '#22c55e' : '#f0fff4' }}>
            {files.length ? `${files.length} fichier(s) prêt(s)` : 'Glissez vos fichiers ici'}
          </div>
          <div style={{ fontSize:13, color:'rgba(240,255,244,0.4)', textAlign:'center' }}>
            {files.length ? files.map(f=>f.name).join('\n') : 'ou cliquez pour sélectionner • .xlsx, .xls'}
          </div>
          {files.length > 0 && !uploaded && (
            <button onClick={e=>{e.preventDefault();handleUpload()}} disabled={loading}
              className="btn btn-primary" style={{ marginTop:8 }}>
              {loading ? '⏳ Upload...' : '↑ Uploader'}
            </button>
          )}
        </label>
      </div>

      {/* File list */}
      {results.length > 0 && (
        <div className="card" style={{ marginTop:20, overflow:'hidden' }}>
          <div style={{ display:'grid', gridTemplateColumns:'1fr auto', padding:'12px 22px', borderBottom:'1px solid var(--border)', background:'rgba(34,197,94,0.04)' }}>
            <span style={{ fontSize:11, fontWeight:700, color:'var(--text-muted)', letterSpacing:'1.5px', textTransform:'uppercase' }}>Fichier</span>
            <span style={{ fontSize:11, fontWeight:700, color:'var(--text-muted)', letterSpacing:'1.5px', textTransform:'uppercase' }}>Statut</span>
          </div>
          {results.map((f,i) => (
            <div key={i} style={{ display:'grid', gridTemplateColumns:'1fr auto', alignItems:'center', padding:'14px 22px', borderBottom: i<results.length-1 ? '1px solid var(--border)' : 'none' }}>
              <div style={{ display:'flex', alignItems:'center', gap:10 }}>
                <span style={{ fontSize:16 }}>📊</span>
                <span style={{ fontSize:13, color:'var(--text-secondary)', fontFamily:'JetBrains Mono,monospace', fontSize:12 }}>{f.filename}</span>
              </div>
              {f.valid
                ? <span className="badge badge-green">✓ Valide</span>
                : <span className="badge badge-red">✗ Erreur</span>
              }
            </div>
          ))}
        </div>
      )}

      {/* Action buttons */}
      {uploaded && (
        <div style={{ display:'flex', gap:12, justifyContent:'center', marginTop:28 }}>
          <button onClick={() => navigate('/resultats')} className="btn btn-outline">📈 Visualiser</button>
          <button onClick={() => navigate('/defaut')} className="btn btn-primary">⚠ Analyser les défauts</button>
        </div>
      )}

      <style>{`@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}`}</style>
    </div>
  )
}
