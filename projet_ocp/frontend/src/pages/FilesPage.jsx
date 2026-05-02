import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { uploadFile } from '../services/api'

const TAGS = [
  { icon:'⚙', label:'Maintenance' },
  { icon:'🚛', label:'Engin' },
  { icon:'🏭', label:'Usine' },
  { icon:'⚡', label:'Industrie' },
]

export default function FilesPage() {
  const navigate = useNavigate()
  const [file, setFile]         = useState(null)
  const [result, setResult]     = useState(null)
  const [loading, setLoading]   = useState(false)
  const [error, setError]       = useState(null)
  const [uploaded, setUploaded] = useState(false)
  const [drag, setDrag]         = useState(false)
  const [activeTag, setActiveTag] = useState('Engin')

  function handleFileChange(e) {
    const f = e.target.files[0]
    if (f) { setFile(f); setResult(null); setUploaded(false); setError(null) }
  }

  function handleDrop(e) {
    e.preventDefault(); setDrag(false)
    const f = Array.from(e.dataTransfer.files).find(f => f.name.match(/\.xlsx?$/i))
    if (f) { setFile(f); setResult(null); setUploaded(false); setError(null) }
  }

  async function handleUpload() {
    if (!file) { setError('Sélectionnez un fichier .xlsx'); return }
    setLoading(true); setError(null)
    try {
      const data = await uploadFile(file)
      setResult(data)
      setUploaded(true)
    } catch (err) {
      setError(err.message || 'Erreur de connexion — vérifiez que le backend est démarré.')
    } finally {
      setLoading(false)
    }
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

      <h1 className="page-title">
        Fichiers Capteurs
        <span style={{ background:'rgba(34,197,94,0.15)', border:'1px solid rgba(34,197,94,0.3)', color:'#22c55e', borderRadius:99, padding:'6px 16px', fontSize:14, fontWeight:700, letterSpacing:'1px' }}>MAINTENANCE 4.0</span>
      </h1>
      <p className="page-subtitle">Importez votre fichier Excel de capteurs pour détecter les défauts et lancer la prédiction LSTM</p>

      {error && <div style={{ background:'rgba(239,68,68,0.1)', border:'1px solid rgba(239,68,68,0.3)', borderRadius:10, padding:'12px 18px', color:'#fca5a5', fontSize:13, marginBottom:24 }}>{error}</div>}

      <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:20 }}>
        {/* Machine image */}
        <div className="card" style={{ padding:32, display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', minHeight:320, background:'linear-gradient(135deg, rgba(34,197,94,0.06), rgba(6,21,16,0.9))' }}>
          <img src="/chargeuse994F.png" alt="CAT 994F"
            style={{ width:'90%', maxWidth:380, filter:'drop-shadow(0 8px 32px rgba(34,197,94,0.25)) drop-shadow(0 0 2px rgba(0,0,0,0.8))', animation:'float 4s ease-in-out infinite' }} />
          <div style={{ marginTop:20, textAlign:'center' }}>
            <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:22, fontWeight:900, color:'#f0fff4' }}>CHARGEUSE CAT 994F</div>
            <div style={{ fontSize:12, color:'rgba(240,255,244,0.45)', marginTop:4 }}>Engin minier — OCP Mines de phosphates</div>
          </div>
        </div>

        {/* Drop zone */}
        <label className="card"
          onDragOver={e=>{e.preventDefault();setDrag(true)}}
          onDragLeave={()=>setDrag(false)}
          onDrop={handleDrop}
          style={{ display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', minHeight:320, cursor:'pointer', padding:32, border: drag ? '1.5px dashed #22c55e' : '1.5px dashed rgba(34,197,94,0.25)', background: drag ? 'rgba(34,197,94,0.06)' : 'var(--bg-card)', transition:'all 0.2s', gap:16 }}>
          <input type="file" accept=".xlsx,.xls" onChange={handleFileChange} style={{display:'none'}} />
          <div style={{ fontSize:52 }}>📁</div>
          <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:26, fontWeight:900, color: drag ? '#22c55e' : '#f0fff4' }}>
            {file ? file.name : 'Glissez votre fichier ici'}
          </div>
          <div style={{ fontSize:13, color:'rgba(240,255,244,0.4)', textAlign:'center' }}>
            {file ? `${(file.size/1024/1024).toFixed(2)} MB` : 'ou cliquez pour sélectionner • .xlsx, .xls'}
          </div>
          {file && !uploaded && (
            <button onClick={e=>{e.preventDefault();handleUpload()}} disabled={loading}
              className="btn btn-primary" style={{ marginTop:8 }}>
              {loading ? '⏳ Chargement...' : '↑ Uploader'}
            </button>
          )}
        </label>
      </div>

      {/* Résultat upload */}
      {result && (
        <div className="card" style={{ marginTop:20, overflow:'hidden' }}>
          <div style={{ padding:'14px 22px', borderBottom:'1px solid var(--border)', background:'rgba(34,197,94,0.04)', display:'flex', alignItems:'center', gap:10 }}>
            <span style={{ fontSize:16 }}>✅</span>
            <span style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:18, fontWeight:700, color:'#22c55e' }}>{result.filename}</span>
            <span className="badge badge-green" style={{ marginLeft:'auto' }}>Valide</span>
          </div>
          <div style={{ display:'grid', gridTemplateColumns:'repeat(3,1fr)', gap:0 }}>
            {[
              { label:'Points chargés', val: result.nb_points?.toLocaleString() },
              { label:'Date début',     val: result.date_debut?.slice(0,10) },
              { label:'Date fin',       val: result.date_fin?.slice(0,10) },
            ].map(({ label, val }) => (
              <div key={label} style={{ padding:'16px 22px', borderRight:'1px solid var(--border)', textAlign:'center' }}>
                <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:24, fontWeight:900, color:'#f0fff4' }}>{val}</div>
                <div style={{ fontSize:11, color:'var(--text-muted)', marginTop:4 }}>{label}</div>
              </div>
            ))}
          </div>
          {result.label_counts && (
            <div style={{ padding:'12px 22px', borderTop:'1px solid var(--border)', display:'flex', gap:20, flexWrap:'wrap' }}>
              {Object.entries(result.label_counts).map(([label, count]) => {
                const color = label === 'Normal' ? '#22c55e' : label === 'Anomalie' ? '#ef4444' : '#f59e0b'
                return (
                  <div key={label} style={{ display:'flex', alignItems:'center', gap:6 }}>
                    <div style={{ width:8, height:8, borderRadius:'50%', background:color }} />
                    <span style={{ fontSize:12, color:'var(--text-secondary)' }}>{label}: <strong style={{ color }}>{count?.toLocaleString()}</strong></span>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}

      {/* Boutons action */}
      {uploaded && (
        <div style={{ display:'flex', gap:12, justifyContent:'center', marginTop:28 }}>
          <button onClick={() => navigate('/defaut')} className="btn btn-outline">⚠ Analyser les défauts</button>
          <button onClick={() => navigate('/sante')} className="btn btn-outline">❤ Santé engin</button>
          <button onClick={() => navigate('/resultats')} className="btn btn-primary">📈 Prédiction LSTM →</button>
        </div>
      )}

      <style>{`@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}`}</style>
    </div>
  )
}
