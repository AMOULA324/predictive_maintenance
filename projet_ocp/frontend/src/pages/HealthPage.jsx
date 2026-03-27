import React, { useState, useEffect } from 'react'
import { getEngineHealth } from '../services/api'

const COLOR_MAP  = { green:'#22c55e', red:'#ef4444', orange:'#f97316', gray:'#6b7280' }
const GLOW_MAP   = { green:'rgba(34,197,94,0.25)', red:'rgba(239,68,68,0.25)', orange:'rgba(249,115,22,0.25)', gray:'rgba(107,114,128,0.15)' }
const LABEL_MAP  = { green:'Normal', red:'Critique', orange:'Attention', gray:'Info' }

const LEGENDS = [
  { sym:'!', symColor:'#22c55e', desc:'Aucun défaut au niveau des capteurs' },
  { sym:'!', symColor:'#ef4444', desc:'Capteur(s) criticité 1 — Défaut de données' },
  { sym:'!', symColor:'#f97316', desc:'Capteur(s) criticité 2 — Défaut de données' },
  { sym:'!', symColor:'#6b7280', desc:'Capteur(s) criticité 3 — Défaut de données' },
  { sym:'🚛', symColor:'#22c55e', desc:'Aucun paramètre ne dépasse le seuil' },
  { sym:'🚛', symColor:'#ef4444', desc:'Paramètre(s) criticité 1 — Seuil dépassé' },
  { sym:'🚛', symColor:'#f97316', desc:'Paramètre(s) criticité 2 — Seuil dépassé' },
  { sym:'🚛', symColor:'#6b7280', desc:'Paramètre(s) criticité 3 — Seuil dépassé' },
]

export default function HealthPage() {
  const [health, setHealth]   = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getEngineHealth()
      .then(setHealth)
      .catch(()=>setHealth({ truck_color:'gray', alert_color:'gray', exceeds_max_count:0, exceeds_min_count:0, faulty_sensors_count:0 }))
      .finally(()=>setLoading(false))
  }, [])

  if (loading) return <div style={{ display:'flex', alignItems:'center', justifyContent:'center', minHeight:'60vh' }}><div className="spinner" /></div>

  const tColor = COLOR_MAP[health.truck_color] || '#6b7280'
  const aColor = COLOR_MAP[health.alert_color] || '#22c55e'
  const tGlow  = GLOW_MAP[health.truck_color]  || GLOW_MAP.gray
  const totalIssues = health.exceeds_max_count + health.exceeds_min_count + health.faulty_sensors_count

  return (
    <div className="page">
      <h1 className="page-title">Indicateur Santé de l'Engin</h1>
      <p className="page-subtitle">CHARGEUSE 994F — Évaluation globale en temps réel</p>

      {/* Main status card */}
      <div className="card" style={{ padding:'40px 32px', marginBottom:28, textAlign:'center', border:`1px solid ${tColor}28`, boxShadow:`0 0 50px ${tGlow}`, background:'var(--bg-card)' }}>
        {/* Alert symbol */}
        <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:56, fontWeight:900, color:aColor, lineHeight:1, marginBottom:8, textShadow:`0 0 24px ${aColor}60` }}>!</div>

        {/* Machine image */}
        <div style={{ position:'relative', width:'100%', maxWidth:440, margin:'0 auto 28px' }}>
          <img src="/chargeuse994F.png" alt="CAT 994F"
            style={{ width:'100%', filter:`drop-shadow(0 0 28px ${tGlow}) drop-shadow(0 4px 14px rgba(0,0,0,0.8))`, transition:'filter 0.5s' }} />
          <div style={{ position:'absolute', inset:0, background:`radial-gradient(ellipse at 60% 40%, ${tColor}14 0%, transparent 65%)`, pointerEvents:'none', borderRadius:12 }} />
          {/* Status label */}
          <div style={{ position:'absolute', bottom:8, right:12, background:`${tColor}22`, border:`1px solid ${tColor}55`, borderRadius:99, padding:'4px 12px', fontSize:12, fontWeight:700, color:tColor }}>
            {LABEL_MAP[health.truck_color]}
          </div>
        </div>

        {/* Stats row */}
        <div style={{ display:'flex', justifyContent:'center', gap:40 }}>
          {[
            { label:'Dépassements MAX', val:health.exceeds_max_count, color:'#ef4444' },
            { label:'Dépassements MIN', val:health.exceeds_min_count, color:'#f97316' },
            { label:'Capteurs défaillants', val:health.faulty_sensors_count, color:'#6b7280' },
          ].map(({ label, val, color }) => (
            <div key={label} style={{ textAlign:'center' }}>
              <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:40, fontWeight:900, color, lineHeight:1 }}>{val}</div>
              <div style={{ fontSize:11, color:'var(--text-secondary)', marginTop:4 }}>{label}</div>
            </div>
          ))}
        </div>

        {totalIssues === 0 && (
          <div style={{ marginTop:20, background:'rgba(34,197,94,0.1)', border:'1px solid rgba(34,197,94,0.25)', borderRadius:10, padding:'10px 20px', display:'inline-block', fontSize:13, color:'#22c55e', fontWeight:600 }}>
            ✓ Tous les paramètres sont dans les limites normales
          </div>
        )}
      </div>

      {/* Legend table */}
      <div className="card" style={{ overflow:'hidden' }}>
        <div style={{ padding:'14px 24px', borderBottom:'1px solid var(--border)', background:'rgba(34,197,94,0.03)', display:'grid', gridTemplateColumns:'100px 1fr' }}>
          <span style={{ fontSize:10, fontWeight:700, letterSpacing:'1.5px', textTransform:'uppercase', color:'var(--text-muted)' }}>Symbole</span>
          <span style={{ fontSize:10, fontWeight:700, letterSpacing:'1.5px', textTransform:'uppercase', color:'var(--text-muted)' }}>Description</span>
        </div>
        {LEGENDS.map((row, i) => (
          <div key={i} style={{ display:'grid', gridTemplateColumns:'100px 1fr', alignItems:'center', padding:'14px 24px', borderBottom: i<LEGENDS.length-1 ? '1px solid var(--border)' : 'none', transition:'background 0.15s' }}
            onMouseEnter={e=>e.currentTarget.style.background='rgba(34,197,94,0.03)'}
            onMouseLeave={e=>e.currentTarget.style.background='transparent'}>
            <div style={{ textAlign:'center' }}>
              <span style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:22, fontWeight:900, color:row.symColor, textShadow:`0 0 8px ${row.symColor}55` }}>{row.sym}</span>
            </div>
            <span style={{ fontSize:13, color:'var(--text-secondary)' }}>{row.desc}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
