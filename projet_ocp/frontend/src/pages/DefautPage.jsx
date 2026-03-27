import React, { useState, useEffect } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, ResponsiveContainer, Legend } from 'recharts'
import { getDefauts, getSensorDetail } from '../services/api'

const CRIT_COLOR = { 1:'#ef4444', 2:'#f97316', 3:'#6b7280' }

function SensorChart({ sensorName }) {
  const [data, setData] = useState(null)
  useEffect(() => { getSensorDetail(sensorName).then(setData).catch(()=>setData(null)) }, [sensorName])
  if (!data) return <div style={{ padding:20, textAlign:'center', color:'var(--text-muted)', fontSize:13 }}>Chargement...</div>
  const chartData = (data.data||[]).map(r => ({ date:r.Date?.slice(0,16), value:r[sensorName] }))
  return (
    <div style={{ marginTop:12 }}>
      <ResponsiveContainer width="100%" height={180}>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(34,197,94,0.05)" />
          <XAxis dataKey="date" tick={{ fill:'rgba(240,255,244,0.25)', fontSize:9 }} interval={Math.floor(chartData.length/5)} axisLine={false} tickLine={false} />
          <YAxis tick={{ fill:'rgba(240,255,244,0.25)', fontSize:9 }} axisLine={false} tickLine={false} />
          <Tooltip formatter={(v) => [v?.toFixed(2),'Valeur']} contentStyle={{ background:'#051008', border:'1px solid rgba(34,197,94,0.2)', borderRadius:8, fontSize:12 }} />
          {data.threshold_max && <ReferenceLine y={data.threshold_max} stroke="#ef4444" strokeDasharray="4 3" strokeOpacity={0.7} label={{ value:'Max', position:'right', fontSize:9, fill:'#ef4444' }} />}
          {data.threshold_min && <ReferenceLine y={data.threshold_min} stroke="#f97316" strokeDasharray="4 3" strokeOpacity={0.7} label={{ value:'Min', position:'right', fontSize:9, fill:'#f97316' }} />}
          <Line type="monotone" dataKey="value" stroke="#f5a623" dot={false} strokeWidth={1.5} name="Valeur" />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

function Accordion({ sensor, color }) {
  const [open, setOpen] = useState(false)
  const pct = (sensor.over_max_pct || sensor.under_min_pct || sensor.fault_percentage || 0).toFixed(2)
  return (
    <div className="accordion" style={{ borderColor: open ? color+'55' : undefined }}>
      <div className="accordion-header" onClick={() => setOpen(o=>!o)}>
        <div style={{ display:'flex', alignItems:'center', gap:12 }}>
          <div style={{ width:9, height:9, borderRadius:'50%', background:color, boxShadow:`0 0 7px ${color}`, flexShrink:0 }} />
          <span style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:18, fontWeight:700, color:'#f0fff4' }}>{sensor.sensor}</span>
          <span style={{ fontSize:11, color:'rgba(240,255,244,0.4)' }}>{sensor.unit}</span>
        </div>
        <div style={{ display:'flex', alignItems:'center', gap:14 }}>
          <span style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:22, fontWeight:900, color }}>{pct}%</span>
          <span style={{ color: open ? color : 'rgba(240,255,244,0.3)', transform: open?'rotate(180deg)':'none', display:'inline-block', transition:'all 0.2s', fontSize:14 }}>▲</span>
        </div>
      </div>
      {open && <div className="accordion-body"><SensorChart sensorName={sensor.sensor} /></div>}
    </div>
  )
}

const SectionTitle = ({ label }) => (
  <div style={{ display:'flex', alignItems:'center', gap:10, margin:'28px 0 14px' }}>
    <span style={{ fontFamily:'Barlow,sans-serif', fontSize:10, fontWeight:700, letterSpacing:'2px', textTransform:'uppercase', color:'var(--gold)' }}>{label}</span>
    <div style={{ flex:1, height:1, background:'var(--border)' }} />
  </div>
)

export default function DefautPage() {
  const [analysis, setAnalysis] = useState(null)
  const [loading, setLoading]   = useState(true)
  const [toasts, setToasts]     = useState([])

  useEffect(() => {
    getDefauts()
      .then(data => {
        setAnalysis(data)
        const alerts = [
          ...(data.exceeds_max||[]).map(s=>({ id:`max-${s.sensor}`, msg:`${s.sensor} dépasse le seuil maximum`, color:'#ef4444' })),
          ...(data.exceeds_min||[]).map(s=>({ id:`min-${s.sensor}`, msg:`${s.sensor} est sous le seuil minimum`, color:'#f97316' })),
        ]
        setToasts(alerts.slice(0,4))
      })
      .catch(() => setAnalysis({ exceeds_max:[], exceeds_min:[], faulty_sensors:[] }))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div style={{ display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', minHeight:'60vh', gap:16 }}>
      <div className="spinner" />
    </div>
  )

  return (
    <div style={{ display:'flex', minHeight:'calc(100vh - 66px)' }}>
      {/* Left panel */}
      <div style={{ width:280, flexShrink:0, borderRight:'1px solid var(--border)', padding:28, background:'#061510' }}>
        <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:22, fontWeight:900, color:'#f0fff4', marginBottom:4 }}>CHARGEUSE 994F</div>
        <div style={{ fontSize:10, color:'var(--text-secondary)', marginBottom:22, letterSpacing:'1px', textTransform:'uppercase' }}>Engin minier — OCP</div>

        {/* Machine image */}
        <div style={{ background:'linear-gradient(135deg,rgba(34,197,94,0.06),rgba(6,21,16,0.95))', borderRadius:14, border:'1px solid var(--border)', padding:14, marginBottom:22, position:'relative', overflow:'hidden' }}>
          <img src="/chargeuse994F.png" alt="CAT 994F" style={{ width:'100%', borderRadius:8, filter:'drop-shadow(0 4px 12px rgba(0,0,0,0.7))' }} />
          {/* Status dots overlaid */}
          <svg viewBox="0 0 260 160" width="100%" style={{ position:'absolute', top:0, left:0, pointerEvents:'none' }}>
            {(analysis?.exceeds_max?.length > 0) && <>
              <circle cx="158" cy="58" r="7" fill="#ef4444" opacity="0.95"/>
              <circle cx="158" cy="58" r="14" fill="#ef4444" opacity="0.18"/>
            </>}
            {(analysis?.exceeds_min?.length > 0) && <>
              <circle cx="120" cy="100" r="7" fill="#f97316" opacity="0.95"/>
              <circle cx="120" cy="100" r="14" fill="#f97316" opacity="0.18"/>
            </>}
            <circle cx="210" cy="145" r="7" fill="#22c55e" opacity="0.95"/>
            <circle cx="210" cy="145" r="14" fill="#22c55e" opacity="0.18"/>
          </svg>
        </div>

        {/* Counters */}
        <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:8, marginBottom:20 }}>
          {[
            { label:'Seuil MAX', val:analysis?.exceeds_max?.length||0, color:'#ef4444' },
            { label:'Seuil MIN', val:analysis?.exceeds_min?.length||0, color:'#f97316' },
            { label:'Défauts',   val:analysis?.faulty_sensors?.length||0, color:'#6b7280' },
            { label:'Normal',    val:5-(analysis?.exceeds_max?.length||0), color:'#22c55e' },
          ].map(({ label, val, color }) => (
            <div key={label} style={{ background:'var(--bg-card)', border:`1px solid ${color}22`, borderRadius:10, padding:'12px 14px', textAlign:'center' }}>
              <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:26, fontWeight:900, color }}>{val}</div>
              <div style={{ fontSize:10, color:'var(--text-muted)', marginTop:2 }}>{label}</div>
            </div>
          ))}
        </div>

        {/* Legend */}
        <div>
          <div style={{ fontSize:10, fontWeight:700, letterSpacing:'1.5px', textTransform:'uppercase', color:'var(--text-muted)', marginBottom:10 }}>Légende</div>
          {[
            { color:'#22c55e', label:'Aucun défaut détecté' },
            { color:'#ef4444', label:'Criticité 1 — Critique' },
            { color:'#f97316', label:'Criticité 2 — Attention' },
            { color:'#6b7280', label:'Criticité 3 — Info' },
          ].map(({ color, label }) => (
            <div key={color} style={{ display:'flex', alignItems:'center', gap:8, marginBottom:8 }}>
              <div style={{ width:9, height:9, borderRadius:'50%', background:color, boxShadow:`0 0 6px ${color}55`, flexShrink:0 }} />
              <span style={{ fontSize:11, color:'var(--text-secondary)' }}>{label}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Right panel */}
      <div style={{ flex:1, padding:32, overflowY:'auto' }}>
        <div style={{ display:'flex', alignItems:'center', justifyContent:'space-between', marginBottom:8 }}>
          <h1 style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:36, fontWeight:900, color:'#f0fff4' }}>Détection des Défauts</h1>
          <span style={{ fontSize:12, color:'var(--text-muted)' }}>{analysis?.total_records?.toLocaleString()||0} enregistrements</span>
        </div>

        <SectionTitle label="Capteurs dépassant le seuil Maximum" />
        {!analysis?.exceeds_max?.length
          ? <div style={{ textAlign:'center', padding:'20px 0', color:'var(--text-muted)', fontSize:13 }}>✓ Aucun dépassement de seuil maximum</div>
          : analysis.exceeds_max.map(s => <Accordion key={s.sensor} sensor={s} color={CRIT_COLOR[s.criticality]||'#ef4444'} />)
        }

        <SectionTitle label="Capteurs dépassant le seuil Minimum" />
        {!analysis?.exceeds_min?.length
          ? <div style={{ textAlign:'center', padding:'20px 0', color:'var(--text-muted)', fontSize:13 }}>✓ Aucun dépassement de seuil minimum</div>
          : analysis.exceeds_min.map(s => <Accordion key={s.sensor} sensor={s} color={CRIT_COLOR[s.criticality]||'#f97316'} />)
        }

        {analysis?.faulty_sensors?.length > 0 && <>
          <SectionTitle label="Capteurs présentant des défauts" />
          {analysis.faulty_sensors.map(s => <Accordion key={s.sensor} sensor={s} color="#6b7280" />)}
        </>}
      </div>

      {/* Toasts */}
      <div style={{ position:'fixed', top:80, right:24, display:'flex', flexDirection:'column', gap:8, zIndex:300 }}>
        {toasts.map(t => (
          <div key={t.id} style={{ background:'#051008', border:`1px solid ${t.color}55`, borderRadius:12, padding:'12px 16px', width:290, boxShadow:'0 8px 32px rgba(0,0,0,0.6)' }}>
            <button onClick={()=>setToasts(ts=>ts.filter(x=>x.id!==t.id))} style={{ float:'right', background:'none', border:'none', color:'rgba(240,255,244,0.3)', cursor:'pointer', fontSize:14 }}>✕</button>
            <div style={{ fontSize:10, fontWeight:700, color:t.color, letterSpacing:'1px', textTransform:'uppercase', marginBottom:5 }}>⚠ Attention</div>
            <div style={{ fontSize:12, color:'var(--text-secondary)', lineHeight:1.5 }}>{t.msg}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
