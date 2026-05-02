import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { uploadFile } from '../services/api'

const SENSORS = [
  'CH994.P1.Pression huile moteur',
  'CH994.P1.Régime moteur',
  'CH994.P1.Température sortie convertisseur',
  'CH994.P1.Température liquide refroidissement',
  'CH994.P2.Régime sortie convertisseur',
  'CH994.P1.Température huile direction',
]

export default function PredictionFilesPage() {
  const navigate = useNavigate()
  const [files, setFiles]     = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError]     = useState(null)
  const [success, setSuccess] = useState(false)
  const [drag, setDrag]       = useState(false)

  function handleFileChange(e) { setFiles(Array.from(e.target.files)); setError(null) }
  function handleDrop(e) { e.preventDefault(); setDrag(false); const f=Array.from(e.dataTransfer.files).filter(f=>f.name.match(/\.xlsx?$/i)); if(f.length){setFiles(f);setError(null)} }

  async function handlePredict() {
    if (!files.length) { setError('Sélectionnez au moins un fichier.'); return }
    setLoading(true); setError(null)
    try { await uploadFile(files[0]); setSuccess(true); setTimeout(()=>navigate('/resultats'),1000) }
    catch { setError('Erreur. Vérifiez que le backend est démarré.') }
    finally { setLoading(false) }
  }

  return (
    <div className="page">
      <h1 className="page-title">Fichiers de Prédiction</h1>
      <p className="page-subtitle">Sélectionnez les fichiers contenant les paramètres pour la prédiction LSTM</p>

      {/* Sensors card — dark inner card like screenshot */}
      <div style={{ background:'#051008', border:'1px solid rgba(34,197,94,0.12)', borderRadius:16, padding:'28px 32px', marginBottom:24 }}>
        <div style={{ fontSize:12, fontWeight:700, letterSpacing:'2px', textTransform:'uppercase', color:'var(--gold)', marginBottom:20 }}>
          Paramètres attendus
        </div>
        <div style={{ display:'flex', flexWrap:'wrap', gap:10 }}>
          {SENSORS.map(s => (
            <span key={s} style={{ background:'rgba(245,166,35,0.08)', border:'1px solid rgba(245,166,35,0.25)', color:'var(--gold)', borderRadius:99, padding:'7px 16px', fontSize:12, fontWeight:600 }}>{s}</span>
          ))}
        </div>
      </div>

      {error   && <div style={{ background:'rgba(239,68,68,0.1)', border:'1px solid rgba(239,68,68,0.3)', borderRadius:10, padding:'12px 18px', color:'#fca5a5', fontSize:13, marginBottom:16 }}>{error}</div>}
      {success && <div style={{ background:'rgba(34,197,94,0.1)', border:'1px solid rgba(34,197,94,0.3)', borderRadius:10, padding:'12px 18px', color:'#86efac', fontSize:13, marginBottom:16 }}>✓ Fichiers chargés — Redirection...</div>}

      {/* Drop zone */}
      <label className="card"
        onDragOver={e=>{e.preventDefault();setDrag(true)}} onDragLeave={()=>setDrag(false)} onDrop={handleDrop}
        style={{ display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', padding:56, cursor:'pointer', border: drag?'1.5px dashed #22c55e':'1.5px dashed rgba(34,197,94,0.2)', background: drag?'rgba(34,197,94,0.04)':'var(--bg-card)', transition:'all 0.2s', gap:14 }}>
        <input type="file" multiple accept=".xlsx,.xls" onChange={handleFileChange} style={{display:'none'}} />
        <div style={{ fontSize:48 }}>📊</div>
        <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:24, fontWeight:900, color: drag?'#22c55e':'#f0fff4' }}>
          {files.length ? `${files.length} fichier(s) sélectionné(s)` : 'Cliquez ou glissez votre fichier'}
        </div>
        <div style={{ fontSize:13, color:'rgba(240,255,244,0.4)' }}>Format accepté : .xlsx</div>
      </label>

      <div style={{ display:'flex', justifyContent:'center', marginTop:28 }}>
        <button onClick={handlePredict} disabled={loading||!files.length} className="btn btn-gold"
          style={{ fontSize:15, padding:'14px 44px', opacity:(!loading&&files.length)?1:0.45 }}>
          {loading ? '⏳ Chargement...' : '⊙ Lancer la Prédiction'}
        </button>
      </div>
    </div>
  )
}
