import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, Legend, ResponsiveContainer } from 'recharts'
import { runPrediction } from '../services/api'

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div style={{ background:'#051008', border:'1px solid rgba(34,197,94,0.2)', borderRadius:8, padding:'8px 14px', fontSize:12 }}>
      <div style={{ color:'rgba(240,255,244,0.5)', marginBottom:5 }}>{label}</div>
      {payload.map((p,i) => <div key={i} style={{ color:p.color, fontWeight:700 }}>{p.name}: {p.value?.toFixed(2)}</div>)}
    </div>
  )
}

function SensorAccordion({ sensorData, historicalData }) {
  const [open, setOpen] = useState(false)
  const hist = (historicalData||[]).slice(-100).map(h => ({ date:h.Date?.slice(0,16), valeur:h[sensorData.sensor] }))
  const pred = (sensorData.prediction_dates||[]).map((d,i) => ({ date:d.slice(0,16), prediction:sensorData.prediction_values?.[i] }))
  const combined = [...hist, ...pred]
  const hasAlert = sensorData.threshold_max && (sensorData.prediction_values||[]).some(v => v > sensorData.threshold_max)

  return (
    <div className="accordion" style={{ borderColor: open ? 'rgba(34,197,94,0.25)' : undefined }}>
      <div className="accordion-header" onClick={() => setOpen(o=>!o)} style={{ borderColor: open ? 'rgba(34,197,94,0.25)' : undefined }}>
        <div style={{ display:'flex', alignItems:'center', gap:12 }}>
          <div style={{ width:4, height:26, background: open?'#22c55e':'rgba(34,197,94,0.3)', borderRadius:99, transition:'background 0.2s' }} />
          <span style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:20, fontWeight:800, color:'#f0fff4' }}>{sensorData.sensor}</span>
          {sensorData.unit && <span style={{ fontSize:12, color:'rgba(240,255,244,0.4)' }}>({sensorData.unit})</span>}
          {hasAlert && <span className="badge badge-red" style={{ fontSize:10, padding:'3px 9px' }}>⚠ Alerte</span>}
        </div>
        <span style={{ color: open ? '#22c55e' : 'rgba(240,255,244,0.4)', fontSize:20, transform: open?'rotate(180deg)':'none', display:'inline-block', transition:'all 0.2s' }}>▲</span>
      </div>
      {open && (
        <div className="accordion-body" style={{ paddingTop:16 }}>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={combined}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(34,197,94,0.06)" />
              <XAxis dataKey="date" tick={{ fill:'rgba(240,255,244,0.3)', fontSize:9 }} interval={Math.floor(combined.length/6)} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill:'rgba(240,255,244,0.3)', fontSize:10 }} axisLine={false} tickLine={false} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize:11, color:'rgba(240,255,244,0.5)' }} />
              {sensorData.threshold_max && <ReferenceLine y={sensorData.threshold_max} stroke="#ef4444" strokeDasharray="5 3" strokeOpacity={0.6} label={{ value:'Max', position:'right', fontSize:9, fill:'#ef4444' }} />}
              {sensorData.threshold_min && <ReferenceLine y={sensorData.threshold_min} stroke="#f97316" strokeDasharray="5 3" strokeOpacity={0.6} label={{ value:'Min', position:'right', fontSize:9, fill:'#f97316' }} />}
              <Line type="monotone" dataKey="valeur" stroke="#22c55e" dot={false} strokeWidth={2} name="Valeur réelle" connectNulls />
              <Line type="monotone" dataKey="prediction" stroke="#f5a623" dot={false} strokeWidth={2} name="Prédiction" strokeDasharray="6 3" connectNulls />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  )
}

export default function PredictionPage() {
  const navigate = useNavigate()
  const [data, setData]       = useState(null)
  const [loading, setLoading] = useState(true)
  const [toasts, setToasts]   = useState([])

  useEffect(() => {
    runPrediction()
      .then(r => { setData(r); setToasts(r.alerts||[]) })
      .catch(() => setData({ sensor_predictions:[], alerts:[], mode:'error' }))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div style={{ display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', minHeight:'60vh', gap:16 }}>
      <div className="spinner" />
      <span style={{ fontSize:14, color:'var(--text-secondary)' }}>Calcul de la prédiction en cours...</span>
    </div>
  )

  const alertCount = data?.alerts?.length || 0
  const modeIsLstm = data?.mode === 'lstm'

  return (
    <div className="page">
      {/* Header */}
      <div style={{ display:'flex', alignItems:'flex-start', justifyContent:'space-between', marginBottom:32 }}>
        <div>
          <h1 className="page-title">Prédiction des Tendances</h1>
          <p className="page-subtitle">Analyse LSTM — 168h passées → 24h futures</p>
        </div>
        <div style={{ background: modeIsLstm ? 'rgba(34,197,94,0.12)' : 'rgba(245,166,35,0.12)', border:`1px solid ${modeIsLstm ? 'rgba(34,197,94,0.3)' : 'rgba(245,166,35,0.3)'}`, borderRadius:99, padding:'8px 18px', display:'flex', alignItems:'center', gap:7, marginTop:8 }}>
          <span style={{ width:8, height:8, borderRadius:'50%', background: modeIsLstm?'#22c55e':'#f5a623', display:'inline-block' }} />
          <span style={{ fontSize:13, fontWeight:700, color: modeIsLstm?'#22c55e':'#f5a623' }}>
            {modeIsLstm ? 'Modèle LSTM entraîné' : 'Mode simulation'}
          </span>
        </div>
      </div>

      {/* Stats */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(3,1fr)', gap:14, marginBottom:32 }}>
        {[
          { label:'Capteurs analysés',  value:data?.sensor_predictions?.length||0, color:'#3b82f6' },
          { label:'Alertes détectées',  value:alertCount, color: alertCount>0?'#22c55e':'#22c55e' },
          { label:'Horizon prédit',     value:'24h', color:'#f5a623' },
        ].map(({ label, value, color }) => (
          <div key={label} className="stat-card">
            <div className="stat-value" style={{ color }}>{value}</div>
            <div className="stat-label">{label}</div>
          </div>
        ))}
      </div>

      {/* Sensors */}
      {!data?.sensor_predictions?.length
        ? <div style={{ textAlign:'center', padding:'60px 0', color:'var(--text-muted)' }}>
            <div style={{ fontSize:32, marginBottom:12 }}>📁</div>
            <div style={{ marginBottom:16, fontSize:14 }}>Aucune donnée disponible</div>
            <button onClick={()=>navigate('/prediction')} className="btn btn-primary">Uploader des fichiers →</button>
          </div>
        : data.sensor_predictions.map(s => (
            <SensorAccordion key={s.sensor} sensorData={s} historicalData={data.historical_data} />
          ))
      }

      {/* Alert toasts */}
      <div style={{ position:'fixed', bottom:28, right:28, display:'flex', flexDirection:'column', gap:8, zIndex:200 }}>
        {toasts.map((t,i) => (
          <div key={i} style={{ background:'#051008', border:'1px solid rgba(239,68,68,0.35)', borderRadius:12, padding:'14px 18px', width:300, boxShadow:'0 8px 32px rgba(0,0,0,0.6)' }}>
            <button onClick={()=>setToasts(ts=>ts.filter((_,j)=>j!==i))} style={{ float:'right', background:'none', border:'none', color:'rgba(240,255,244,0.4)', cursor:'pointer', fontSize:14 }}>✕</button>
            <div style={{ fontSize:10, fontWeight:700, color:'#ef4444', letterSpacing:'1px', textTransform:'uppercase', marginBottom:6 }}>⚠ Alerte Prédiction</div>
            <div style={{ fontSize:12, color:'var(--text-secondary)', lineHeight:1.5, marginBottom:8 }}>
              Panne probable : <strong style={{ color:'#f0fff4' }}>{t.fault_type}</strong>
            </div>
            <button onClick={()=>navigate(`/troubleshooting/${t.fault_type?.replace(/ /g,'-')}`)}
              style={{ fontSize:11, color:'#f5a623', background:'none', border:'none', cursor:'pointer', padding:0, textDecoration:'underline' }}>
              Voir les causes →
            </button>
          </div>
        ))}
      </div>
    </div>
  )
}
