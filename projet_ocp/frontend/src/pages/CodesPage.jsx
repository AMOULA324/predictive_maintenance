// ============================================================
// pages/CodesPage.jsx — Historique codes anomalies VIMS réels
// Données réelles : 994F1 (1373 événements) + 994F2 (659 événements)
// ============================================================
import React, { useState, useEffect } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar, Cell } from 'recharts'

const SEV_COLOR = { 'Critique':'#ef4444', 'Avertissement':'#f97316', 'Information':'#3b82f6' }
const SEV_BG    = { 'Critique':'rgba(239,68,68,0.1)', 'Avertissement':'rgba(249,115,22,0.1)', 'Information':'rgba(59,130,246,0.1)' }

const FMI_LABELS = {
  0:'Au-dessus plage normale', 1:'En dessous plage normale', 2:'Données erratiques',
  3:'Court-circuit haut', 4:'Court-circuit bas', 5:'Circuit ouvert',
  6:'Circuit à la masse', 7:'Mécanique ne répond pas', 8:'Fréquence anormale',
  9:'Taux mise à jour anormal', 12:'Composant défectueux', 13:'Hors calibration'
}

export default function CodesPage() {
  const [engin, setEngin]         = useState('994F1')
  const [severity, setSeverity]   = useState(null)
  const [codes, setCodes]         = useState([])
  const [timeline, setTimeline]   = useState([])
  const [summary, setSummary]     = useState(null)
  const [loading, setLoading]     = useState(true)
  const [search, setSearch]       = useState('')
  const [expanded, setExpanded]   = useState(null)

  useEffect(() => {
    setLoading(true)
    const qs = severity ? `?severity=${severity}&limit=200` : '?limit=200'
    Promise.all([
      fetch(`/api/codes/${engin}${qs}`).then(r=>r.json()),
      fetch(`/api/codes/${engin}/timeline`).then(r=>r.json()),
      fetch('/api/codes/summary').then(r=>r.json()),
    ]).then(([c, t, s]) => {
      setCodes(c.records || [])
      setTimeline(t || [])
      setSummary(s)
    }).catch(()=>setCodes([]))
    .finally(()=>setLoading(false))
  }, [engin, severity])

  const filtered = codes.filter(c =>
    !search || c.code.toLowerCase().includes(search.toLowerCase()) ||
    String(c.cid).includes(search)
  )

  const curSummary = summary?.[engin]

  const CustomTooltip = ({ active, payload, label }) => {
    if (!active || !payload?.length) return null
    return (
      <div style={{ background:'#161a22', border:'1px solid rgba(255,255,255,0.1)', borderRadius:8, padding:'8px 14px', fontSize:12 }}>
        <div style={{ color:'#8892a4', marginBottom:6 }}>{label}</div>
        {payload.map((p,i) => <div key={i} style={{ color:SEV_COLOR[p.name] || p.color, fontWeight:600 }}>{p.name}: {p.value}</div>)}
      </div>
    )
  }

  return (
    <div style={{ maxWidth:1100, margin:'0 auto', padding:'40px 24px' }}>
      {/* Header */}
      <div style={{ display:'flex', alignItems:'flex-start', justifyContent:'space-between', marginBottom:32 }}>
        <div>
          <div style={{ display:'flex', alignItems:'center', gap:10, marginBottom:6 }}>
            <div style={{ width:4, height:32, background:'linear-gradient(180deg,#f5a623,#c47d0e)', borderRadius:99 }} />
            <h1 style={{ fontFamily:'Syne,sans-serif', fontSize:28, fontWeight:800, color:'#f0f2f7', letterSpacing:'-0.5px' }}>
              Historique Codes Anomalies
            </h1>
          </div>
          <p style={{ fontSize:13, color:'#8892a4', paddingLeft:14 }}>
            Données VIMS réelles — Exportées depuis Caterpillar VisionLink
          </p>
        </div>
        {/* Sélecteur engin */}
        <div style={{ display:'flex', gap:8 }}>
          {['994F1','994F2'].map(e => (
            <button key={e} onClick={() => setEngin(e)}
              style={{ padding:'8px 20px', borderRadius:8, fontSize:13, fontWeight:600, cursor:'pointer', border:'none', background: engin===e ? 'linear-gradient(135deg,#f5a623,#c47d0e)' : '#111318', color: engin===e ? '#0a0c10' : '#8892a4', boxShadow: engin===e ? '0 0 16px rgba(245,166,35,0.25)' : 'none', transition:'all 0.2s' }}>
              {e}
            </button>
          ))}
        </div>
      </div>

      {/* Stats cards */}
      {curSummary && (
        <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:12, marginBottom:28 }}>
          {[
            { label:'Total événements', val:curSummary.total_events, color:'#f5a623' },
            { label:'Critiques (gravité 1)', val:curSummary.by_severity?.Critique||0, color:'#ef4444' },
            { label:'Avertissements (grav. 2)', val:curSummary.by_severity?.Avertissement||0, color:'#f97316' },
            { label:'Période couverte', val:curSummary.period_start?.slice(0,7) + ' → ' + curSummary.period_end?.slice(0,7), color:'#3b82f6', small:true },
          ].map(({ label, val, color, small }) => (
            <div key={label} style={{ background:'#111318', border:`1px solid ${color}22`, borderRadius:12, padding:'16px 18px' }}>
              <div style={{ fontFamily:'Syne,sans-serif', fontSize: small ? 13 : 26, fontWeight:800, color, marginBottom:4 }}>{val}</div>
              <div style={{ fontSize:11, color:'#4a5568', textTransform:'uppercase', letterSpacing:'0.5px' }}>{label}</div>
            </div>
          ))}
        </div>
      )}

      {/* Timeline chart */}
      {timeline.length > 0 && (
        <div style={{ background:'#111318', border:'1px solid rgba(255,255,255,0.07)', borderRadius:12, padding:'20px', marginBottom:24 }}>
          <div style={{ fontSize:11, fontWeight:700, letterSpacing:'1px', textTransform:'uppercase', color:'#f5a623', marginBottom:16 }}>
            Évolution mensuelle des anomalies — {engin}
          </div>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={timeline}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
              <XAxis dataKey="month" tick={{ fill:'#4a5568', fontSize:10 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill:'#4a5568', fontSize:10 }} axisLine={false} tickLine={false} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize:11, color:'#8892a4' }} />
              <Bar dataKey="Critique"      stackId="a" fill="#ef4444" radius={[0,0,0,0]} />
              <Bar dataKey="Avertissement" stackId="a" fill="#f97316" radius={[0,0,0,0]} />
              <Bar dataKey="Information"   stackId="a" fill="#3b82f6" radius={[4,4,0,0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Filtres */}
      <div style={{ display:'flex', gap:10, marginBottom:16, flexWrap:'wrap' }}>
        <input
          value={search} onChange={e=>setSearch(e.target.value)}
          placeholder="Rechercher un code ou CID..."
          style={{ flex:1, minWidth:200, background:'#111318', border:'1px solid rgba(255,255,255,0.1)', borderRadius:8, padding:'8px 14px', color:'#f0f2f7', fontSize:13, fontFamily:'Inter,sans-serif', outline:'none' }}
        />
        {[null,1,2,3].map(s => (
          <button key={s} onClick={()=>setSeverity(s)}
            style={{ padding:'7px 14px', borderRadius:8, fontSize:12, fontWeight:500, cursor:'pointer', transition:'all 0.2s', border:'none',
              background: severity===s ? (s===1?'rgba(239,68,68,0.2)':s===2?'rgba(249,115,22,0.2)':s===3?'rgba(59,130,246,0.2)':'rgba(245,166,35,0.15)') : 'rgba(255,255,255,0.04)',
              color: severity===s ? (s===1?'#ef4444':s===2?'#f97316':s===3?'#3b82f6':'#f5a623') : '#8892a4' }}>
            {s===null?'Tous':s===1?'🔴 Critiques':s===2?'🟠 Avertissements':'🔵 Info'}
          </button>
        ))}
        <span style={{ fontSize:12, color:'#4a5568', alignSelf:'center' }}>{filtered.length} résultats</span>
      </div>

      {/* Table des codes */}
      <div style={{ background:'#111318', border:'1px solid rgba(255,255,255,0.07)', borderRadius:12, overflow:'hidden' }}>
        <div style={{ display:'grid', gridTemplateColumns:'2fr 80px 80px 110px 90px 80px', padding:'10px 18px', borderBottom:'1px solid rgba(255,255,255,0.07)', background:'rgba(255,255,255,0.02)' }}>
          {['Code anomalie','CID','FMI','Date','Gravité','Occ.'].map(h => (
            <span key={h} style={{ fontSize:10, fontWeight:700, color:'#4a5568', letterSpacing:'0.8px', textTransform:'uppercase' }}>{h}</span>
          ))}
        </div>

        {loading ? (
          <div style={{ display:'flex', justifyContent:'center', padding:48 }}>
            <div style={{ width:32, height:32, border:'2px solid rgba(255,255,255,0.07)', borderTopColor:'#f5a623', borderRadius:'50%', animation:'spin 0.8s linear infinite' }} />
            <style>{`@keyframes spin{to{transform:rotate(360deg)}}`}</style>
          </div>
        ) : (
          filtered.slice(0, 100).map((c, i) => (
            <div key={i}>
              <div onClick={() => setExpanded(expanded===i?null:i)}
                style={{ display:'grid', gridTemplateColumns:'2fr 80px 80px 110px 90px 80px', alignItems:'center', padding:'12px 18px', borderBottom:'1px solid rgba(255,255,255,0.04)', cursor:'pointer', transition:'background 0.15s',
                  background: expanded===i ? 'rgba(255,255,255,0.04)' : 'transparent' }}
                onMouseEnter={e=>e.currentTarget.style.background='rgba(255,255,255,0.02)'}
                onMouseLeave={e=>e.currentTarget.style.background=expanded===i?'rgba(255,255,255,0.04)':'transparent'}>
                <div style={{ fontSize:12, color:'#c9d1e0', lineHeight:1.4, paddingRight:12 }}>{c.code}</div>
                <div style={{ fontSize:12, fontFamily:'monospace', color:'#f5a623', fontWeight:600 }}>{c.cid || '—'}</div>
                <div style={{ fontSize:12, fontFamily:'monospace', color:'#8892a4' }}>{c.fmi ?? '—'}</div>
                <div style={{ fontSize:11, color:'#4a5568' }}>{c.date?.slice(0,16)}</div>
                <div>
                  <span style={{ background:SEV_BG[c.severity_label]||'rgba(107,114,128,0.1)', color:SEV_COLOR[c.severity_label]||'#6b7280', borderRadius:99, padding:'2px 8px', fontSize:10, fontWeight:600, whiteSpace:'nowrap' }}>
                    {c.severity_label}
                  </span>
                </div>
                <div style={{ fontFamily:'Syne,sans-serif', fontSize:16, fontWeight:700, color:'#f0f2f7' }}>{c.occurrences}</div>
              </div>

              {/* Détail expandé */}
              {expanded===i && (
                <div style={{ background:'rgba(0,0,0,0.25)', padding:'14px 20px', borderBottom:'1px solid rgba(255,255,255,0.07)', display:'grid', gridTemplateColumns:'1fr 1fr 1fr', gap:16 }}>
                  <div>
                    <div style={{ fontSize:10, color:'#4a5568', marginBottom:4, textTransform:'uppercase' }}>Source</div>
                    <div style={{ fontSize:13, color:'#c9d1e0' }}>{c.source}</div>
                  </div>
                  <div>
                    <div style={{ fontSize:10, color:'#4a5568', marginBottom:4, textTransform:'uppercase' }}>Type</div>
                    <div style={{ fontSize:13, color:'#c9d1e0' }}>{c.type}</div>
                  </div>
                  <div>
                    <div style={{ fontSize:10, color:'#4a5568', marginBottom:4, textTransform:'uppercase' }}>Heures service</div>
                    <div style={{ fontSize:13, color:'#c9d1e0' }}>{c.hours ? c.hours + ' h' : '—'}</div>
                  </div>
                  {c.fmi_desc && (
                    <div style={{ gridColumn:'1/-1' }}>
                      <div style={{ fontSize:10, color:'#4a5568', marginBottom:4, textTransform:'uppercase' }}>Description FMI {c.fmi}</div>
                      <div style={{ fontSize:13, color:'#f5a623' }}>{c.fmi_desc}</div>
                    </div>
                  )}
                  {c.location && c.location !== 'nan' && (
                    <div style={{ gridColumn:'1/-1' }}>
                      <div style={{ fontSize:10, color:'#4a5568', marginBottom:4, textTransform:'uppercase' }}>Localisation GPS</div>
                      <div style={{ fontSize:12, fontFamily:'monospace', color:'#8892a4' }}>{c.location}</div>
                    </div>
                  )}
                </div>
              )}
            </div>
          ))
        )}
      </div>
      {filtered.length > 100 && (
        <div style={{ textAlign:'center', padding:'12px', fontSize:12, color:'#4a5568' }}>
          Affichage des 100 premiers résultats sur {filtered.length}
        </div>
      )}
    </div>
  )
}
