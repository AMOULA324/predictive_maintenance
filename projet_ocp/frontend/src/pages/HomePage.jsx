// ============================================================
// pages/HomePage.jsx — Tableau de bord principal OCP
// Affiche les stats réelles 994F1 et 994F2
// ============================================================
import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'

const NAV_CARDS = [
  { to:'/fichiers',             icon:'⬆', label:'Importer données',     desc:'Charger fichiers Excel capteurs',        color:'#3b82f6' },
  { to:'/defaut',               icon:'⚠', label:'Détecter défauts',      desc:'Analyse seuils et défaillances',         color:'#ef4444' },
  { to:'/fichiers-prediction',  icon:'⚙', label:'Lancer prédiction',     desc:'Modèle LSTM 7 jours à venir',            color:'#f97316' },
  { to:'/sante',                icon:'🚛', label:'Santé engin',           desc:'Indicateur global temps réel',           color:'#22c55e' },
  { to:'/codes',                icon:'📋', label:'Historique codes',      desc:'Anomalies VIMS 994F1 & 994F2',           color:'#f5a623' },
  { to:'/chatbot',              icon:'🤖', label:'Diagnostic IA',         desc:'Assistant expert CAT 994F',              color:'#a855f7' },
]

function StatCard({ label, value, sub, color, icon }) {
  return (
    <div style={{ background:'#111318', border:`1px solid ${color}22`, borderRadius:12, padding:'18px 20px' }}>
      <div style={{ display:'flex', alignItems:'center', justifyContent:'space-between', marginBottom:8 }}>
        <span style={{ fontSize:22 }}>{icon}</span>
        <span style={{ fontFamily:'Outfit,sans-serif', fontSize:28, fontWeight:800, color }}>{value}</span>
      </div>
      <div style={{ fontSize:13, fontWeight:500, color:'#c9d1e0' }}>{label}</div>
      {sub && <div style={{ fontSize:11, color:'#4a5568', marginTop:3 }}>{sub}</div>}
    </div>
  )
}

export default function HomePage() {
  const navigate = useNavigate()
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetch('/api/codes/summary')
      .then(r => r.json())
      .then(setSummary)
      .catch(() => setSummary(null))
      .finally(() => setLoading(false))
  }, [])

  const f1 = summary?.['994F1']
  const f2 = summary?.['994F2']

  // Chart data : top codes 994F1
  const chartData = (f1?.top_codes || []).slice(0, 6).map(c => ({
    name: c.code.length > 35 ? c.code.slice(0, 35) + '…' : c.code,
    value: c.occurrences,
  }))

  return (
    <div style={{ maxWidth:1100, margin:'0 auto', padding:'40px 24px' }}>
      {/* Header */}
      <div style={{ display:'flex', alignItems:'center', gap:16, marginBottom:40 }}>
        <img src="/chargeuse994F2.png" alt="CAT 994F" style={{ width:120, borderRadius:10, filter:'drop-shadow(0 4px 16px rgba(0,0,0,0.6))' }} />
        <div>
          <div style={{ fontFamily:'Outfit,sans-serif', fontSize:32, fontWeight:800, color:'#f0f2f7', letterSpacing:'-1px', lineHeight:1.1 }}>
            Système de Maintenance<br />
            <span style={{ color:'#f5a623' }}>Prédictive OCP</span>
          </div>
          <div style={{ fontSize:13, color:'#8892a4', marginTop:6 }}>
            CAT 994F — Chargeuse sur pneus | Mines de phosphates
          </div>
          <div style={{ display:'flex', gap:8, marginTop:10 }}>
            {['994F1', '994F2'].map(e => (
              <span key={e} style={{ background:'rgba(245,166,35,0.1)', border:'1px solid rgba(245,166,35,0.25)', color:'#f5a623', borderRadius:99, padding:'3px 12px', fontSize:12, fontWeight:600 }}>{e}</span>
            ))}
            <span style={{ background:'rgba(34,197,94,0.1)', border:'1px solid rgba(34,197,94,0.25)', color:'#22c55e', borderRadius:99, padding:'3px 12px', fontSize:12 }}>● En service</span>
          </div>
        </div>
      </div>

      {/* Stats réelles */}
      {!loading && summary && (
        <>
          <div style={{ fontSize:11, fontWeight:700, letterSpacing:'1.5px', textTransform:'uppercase', color:'#f5a623', marginBottom:14, display:'flex', alignItems:'center', gap:8 }}>
            Statistiques réelles
            <div style={{ flex:1, height:1, background:'rgba(255,255,255,0.07)' }} />
          </div>
          <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:12, marginBottom:32 }}>
            <StatCard label="Événements 994F1" value={f1?.total_events?.toLocaleString() || '—'} sub={`${f1?.period_start} → ${f1?.period_end}`} color="#f5a623" icon="📊" />
            <StatCard label="Événements 994F2" value={f2?.total_events?.toLocaleString() || '—'} sub={`${f2?.period_start} → ${f2?.period_end}`} color="#3b82f6" icon="📊" />
            <StatCard label="Codes critiques 994F1" value={f1?.by_severity?.Critique || '—'} sub="Gravité 1 — Arrêt machine" color="#ef4444" icon="🔴" />
            <StatCard label="Code le + fréquent" value={f1?.top_codes?.[0]?.occurrences || '—'} sub={f1?.top_codes?.[0]?.code?.slice(0,30) + '…' || ''} color="#f97316" icon="⚠" />
          </div>

          {/* Top codes chart */}
          <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:16, marginBottom:32 }}>
            <div style={{ background:'#111318', border:'1px solid rgba(255,255,255,0.07)', borderRadius:12, padding:'20px' }}>
              <div style={{ fontSize:11, fontWeight:700, letterSpacing:'1px', textTransform:'uppercase', color:'#f5a623', marginBottom:16 }}>Top anomalies 994F1</div>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={chartData} layout="vertical">
                  <XAxis type="number" tick={{ fill:'#4a5568', fontSize:10 }} axisLine={false} tickLine={false} />
                  <YAxis dataKey="name" type="category" tick={{ fill:'#8892a4', fontSize:9 }} width={160} axisLine={false} tickLine={false} />
                  <Tooltip formatter={(v) => [v + ' occurrences', 'Fréquence']} contentStyle={{ background:'#161a22', border:'1px solid rgba(255,255,255,0.1)', borderRadius:8, fontSize:12 }} />
                  <Bar dataKey="value" radius={[0,4,4,0]}>
                    {chartData.map((_, i) => <Cell key={i} fill={i === 0 ? '#ef4444' : i === 1 ? '#f97316' : '#f5a623'} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            {/* Par source */}
            <div style={{ background:'#111318', border:'1px solid rgba(255,255,255,0.07)', borderRadius:12, padding:'20px' }}>
              <div style={{ fontSize:11, fontWeight:700, letterSpacing:'1px', textTransform:'uppercase', color:'#3b82f6', marginBottom:16 }}>Répartition par source — 994F1</div>
              {Object.entries(f1?.by_source || {}).map(([src, cnt], i) => {
                const total = Object.values(f1.by_source).reduce((a,b)=>a+b,0)
                const pct = Math.round(cnt/total*100)
                const colors = ['#f5a623','#3b82f6','#22c55e','#f97316','#a855f7']
                return (
                  <div key={src} style={{ marginBottom:10 }}>
                    <div style={{ display:'flex', justifyContent:'space-between', fontSize:12, marginBottom:4 }}>
                      <span style={{ color:'#c9d1e0' }}>{src}</span>
                      <span style={{ color:colors[i], fontWeight:600 }}>{cnt} ({pct}%)</span>
                    </div>
                    <div style={{ background:'rgba(255,255,255,0.05)', borderRadius:99, height:4 }}>
                      <div style={{ width:`${pct}%`, background:colors[i], height:4, borderRadius:99, transition:'width 0.8s' }} />
                    </div>
                  </div>
                )
              })}
              <div style={{ marginTop:16, paddingTop:12, borderTop:'1px solid rgba(255,255,255,0.07)' }}>
                <div style={{ fontSize:11, fontWeight:700, letterSpacing:'1px', textTransform:'uppercase', color:'#22c55e', marginBottom:10 }}>Par gravité</div>
                {Object.entries(f1?.by_severity || {}).map(([sev, cnt]) => {
                  const color = sev === 'Critique' ? '#ef4444' : sev === 'Avertissement' ? '#f97316' : '#3b82f6'
                  return (
                    <div key={sev} style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:6 }}>
                      <div style={{ display:'flex', alignItems:'center', gap:6 }}>
                        <div style={{ width:8, height:8, borderRadius:'50%', background:color }} />
                        <span style={{ fontSize:12, color:'#8892a4' }}>{sev}</span>
                      </div>
                      <span style={{ fontFamily:'Outfit,sans-serif', fontSize:16, fontWeight:700, color }}>{cnt}</span>
                    </div>
                  )
                })}
              </div>
            </div>
          </div>
        </>
      )}

      {/* Navigation cards */}
      <div style={{ fontSize:11, fontWeight:700, letterSpacing:'1.5px', textTransform:'uppercase', color:'#f5a623', marginBottom:14, display:'flex', alignItems:'center', gap:8 }}>
        Modules du système
        <div style={{ flex:1, height:1, background:'rgba(255,255,255,0.07)' }} />
      </div>
      <div style={{ display:'grid', gridTemplateColumns:'repeat(3,1fr)', gap:12 }}>
        {NAV_CARDS.map(({ to, icon, label, desc, color }) => (
          <div key={to} onClick={() => navigate(to)}
            style={{ background:'#111318', border:`1px solid rgba(255,255,255,0.07)`, borderRadius:12, padding:'20px', cursor:'pointer', transition:'all 0.2s' }}
            onMouseEnter={e => { e.currentTarget.style.borderColor = color + '44'; e.currentTarget.style.background = '#161a22' }}
            onMouseLeave={e => { e.currentTarget.style.borderColor = 'rgba(255,255,255,0.07)'; e.currentTarget.style.background = '#111318' }}>
            <div style={{ fontSize:28, marginBottom:10 }}>{icon}</div>
            <div style={{ fontFamily:'Outfit,sans-serif', fontSize:15, fontWeight:700, color:'#f0f2f7', marginBottom:4 }}>{label}</div>
            <div style={{ fontSize:12, color:'#4a5568' }}>{desc}</div>
            <div style={{ marginTop:12, fontSize:11, color, fontWeight:600 }}>Accéder →</div>
          </div>
        ))}
      </div>
    </div>
  )
}
