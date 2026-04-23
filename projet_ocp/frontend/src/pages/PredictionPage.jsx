import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ReferenceLine, Legend, ResponsiveContainer
} from 'recharts'
import { runPrediction } from '../services/api'

// ── Tooltip graphique ─────────────────────────────────────────
const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div style={{ background:'#051008', border:'1px solid rgba(34,197,94,0.2)', borderRadius:8, padding:'8px 14px', fontSize:12 }}>
      <div style={{ color:'rgba(240,255,244,0.5)', marginBottom:5 }}>{label}</div>
      {payload.map((p, i) => (
        <div key={i} style={{ color: p.color, fontWeight:700 }}>
          {p.name}: {typeof p.value === 'number' ? p.value.toFixed(2) : p.value}
        </div>
      ))}
    </div>
  )
}

// ── Badge couleur selon type alerte ──────────────────────────
function AlertBadge({ type }) {
  const styles = {
    max:     { bg:'rgba(239,68,68,0.15)',  border:'rgba(239,68,68,0.4)',  color:'#ef4444', label:'SEUIL MAX' },
    pre_max: { bg:'rgba(245,158,11,0.15)', border:'rgba(245,158,11,0.4)', color:'#f59e0b', label:'PRE-ALERTE MAX' },
    min:     { bg:'rgba(239,68,68,0.15)',  border:'rgba(239,68,68,0.4)',  color:'#ef4444', label:'SEUIL MIN' },
    pre_min: { bg:'rgba(245,158,11,0.15)', border:'rgba(245,158,11,0.4)', color:'#f59e0b', label:'PRE-ALERTE MIN' },
  }
  const s = styles[type]
  if (!s) return null
  return (
    <span style={{ background:s.bg, border:`1px solid ${s.border}`, color:s.color,
                   borderRadius:99, padding:'2px 10px', fontSize:10, fontWeight:800,
                   letterSpacing:'0.5px' }}>
      ⚠ {s.label}
    </span>
  )
}

// ── Graphique reel + prediction pour un capteur ───────────────
function SensorChart({ sensorData, historicalData, bounds }) {
  const hist = (historicalData || []).slice(-80).map(h => ({
    date:   String(h.Date || '').slice(0, 13) + 'h',
    valeur: h[sensorData.sensor] ?? null,
  }))

  // Sous-echantillonnage : afficher max 200 points sur 2016 (2 semaines)
  const allDates  = sensorData.prediction_dates  || []
  const allValues = sensorData.prediction_values || []
  const step = Math.max(1, Math.floor(allDates.length / 200))
  const pred = allDates
    .filter((_, i) => i % step === 0)
    .map((d, i) => ({
      date:       String(d).slice(0, 13) + 'h',
      prediction: allValues[i * step] ?? null,
    }))

  const combined = [...hist, ...pred]

  const alarmColor   = '#ef4444'
  const normalColor  = '#f59e0b'

  // Domaine Y fixe sur les valeurs physiques reelles (evite l axe ecrase)
  const yMin = bounds?.y_min ?? 'auto'
  const yMax = bounds?.y_max ?? 'auto'

  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={combined}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(34,197,94,0.06)" />
        <XAxis
          dataKey="date"
          tick={{ fill:'rgba(240,255,244,0.3)', fontSize:9 }}
          interval={Math.floor(combined.length / 6)}
          axisLine={false} tickLine={false}
        />
        <YAxis
          tick={{ fill:'rgba(240,255,244,0.3)', fontSize:10 }}
          axisLine={false} tickLine={false}
          domain={[yMin, yMax]}
        />
        <Tooltip content={<CustomTooltip />} />
        <Legend wrapperStyle={{ fontSize:11, color:'rgba(240,255,244,0.5)' }} />

        {/* Seuil alarme */}
        {sensorData.threshold_alarm != null && (
          <ReferenceLine y={sensorData.threshold_alarm} stroke={alarmColor}
            strokeDasharray="5 3" strokeOpacity={0.7}
            label={{ value:`Alarme ${sensorData.threshold_alarm}`, position:'right', fontSize:9, fill:alarmColor }} />
        )}
        {/* Seuil normal max */}
        {sensorData.threshold_max_normal != null && sensorData.alarm_dir === 'max' && (
          <ReferenceLine y={sensorData.threshold_max_normal} stroke={normalColor}
            strokeDasharray="3 3" strokeOpacity={0.5}
            label={{ value:`Normal max ${sensorData.threshold_max_normal}`, position:'right', fontSize:9, fill:normalColor }} />
        )}
        {/* Seuil normal min */}
        {sensorData.threshold_min_normal != null && sensorData.alarm_dir === 'min' && (
          <ReferenceLine y={sensorData.threshold_min_normal} stroke={normalColor}
            strokeDasharray="3 3" strokeOpacity={0.5}
            label={{ value:`Normal min ${sensorData.threshold_min_normal}`, position:'right', fontSize:9, fill:normalColor }} />
        )}

        <Line type="monotone" dataKey="valeur"     stroke="#22c55e" dot={false} strokeWidth={2} name="Valeur réelle"  connectNulls />
        <Line type="monotone" dataKey="prediction" stroke="#f5a623" dot={false} strokeWidth={2} name="Prédiction 28h" strokeDasharray="6 3" connectNulls />
      </LineChart>
    </ResponsiveContainer>
  )
}

// ── Accordeon capteur ─────────────────────────────────────────
function SensorAccordion({ sensorData, historicalData, bounds, defaultOpen }) {
  const [open, setOpen] = useState(defaultOpen)
  const cfg = sensorData

  return (
    <div className="accordion" style={{ borderColor: open ? 'rgba(34,197,94,0.25)' : undefined, marginBottom:8 }}>
      <div className="accordion-header" onClick={() => setOpen(o => !o)}
           style={{ borderColor: open ? 'rgba(34,197,94,0.25)' : undefined }}>
        <div style={{ display:'flex', alignItems:'center', gap:12 }}>
          <div style={{ width:4, height:26, background: open ? '#22c55e' : 'rgba(34,197,94,0.3)',
                        borderRadius:99, transition:'background 0.2s' }} />
          <span style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:18, fontWeight:800, color:'#f0fff4' }}>
            {cfg.label || cfg.sensor}
          </span>
          {cfg.unit && <span style={{ fontSize:12, color:'rgba(240,255,244,0.4)' }}>({cfg.unit})</span>}
          {cfg.alert_type && <AlertBadge type={cfg.alert_type} />}
        </div>
        <div style={{ display:'flex', alignItems:'center', gap:12 }}>
          {cfg.stats && (
            <span style={{ fontSize:12, color:'rgba(240,255,244,0.4)' }}>
              min {cfg.stats.min} | moy {cfg.stats.avg} | max {cfg.stats.max}
            </span>
          )}
          <span style={{ color: open ? '#22c55e' : 'rgba(240,255,244,0.4)', fontSize:20,
                         transform: open ? 'rotate(180deg)' : 'none', display:'inline-block', transition:'all 0.2s' }}>▲</span>
        </div>
      </div>
      {open && (
        <div className="accordion-body" style={{ paddingTop:16 }}>
          <SensorChart sensorData={sensorData} historicalData={historicalData} bounds={bounds} />
        </div>
      )}
    </div>
  )
}

// ── Carte alerte (3 categories) ───────────────────────────────
function AlertCard({ icon, title, color, items, emptyMsg, renderItem }) {
  return (
    <div style={{ background:'#0d1117', border:`1px solid ${color}33`,
                  borderRadius:12, padding:20, marginBottom:20 }}>
      <div style={{ display:'flex', alignItems:'center', gap:10, marginBottom:16 }}>
        <span style={{ fontSize:22 }}>{icon}</span>
        <span style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:20,
                       fontWeight:800, color }}>
          {title}
        </span>
        <span style={{ marginLeft:'auto', background:`${color}22`, border:`1px solid ${color}55`,
                       borderRadius:99, padding:'2px 12px', fontSize:13, fontWeight:700, color }}>
          {items.length}
        </span>
      </div>

      {items.length === 0
        ? <div style={{ color:'rgba(240,255,244,0.3)', fontSize:13, padding:'8px 0' }}>{emptyMsg}</div>
        : items.map((item, i) => (
            <div key={i} style={{ background:'#161b22', borderRadius:8, padding:'12px 16px',
                                  marginBottom:8, display:'flex', flexWrap:'wrap',
                                  alignItems:'center', gap:10 }}>
              {renderItem(item)}
            </div>
          ))
      }
    </div>
  )
}

// ─────────────────────────────────────────────────────────────
// PAGE PRINCIPALE
// ─────────────────────────────────────────────────────────────
export default function PredictionPage() {
  const navigate = useNavigate()
  const [data,    setData]    = useState(null)
  const [loading, setLoading] = useState(true)
  const [tab,     setTab]     = useState('sensors')  // 'sensors' | 'alerts'

  useEffect(() => {
    runPrediction()
      .then(r => setData(r))
      .catch(() => setData({ sensor_predictions:[], exceeds_max:[], exceeds_min:[], faulty_sensors:[], alert_counts:{ total:0 }, mode:'error' }))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div style={{ display:'flex', flexDirection:'column', alignItems:'center',
                  justifyContent:'center', minHeight:'60vh', gap:16 }}>
      <div className="spinner" />
      <span style={{ fontSize:14, color:'var(--text-secondary)' }}>
        Calcul de la prédiction LSTM en cours...
      </span>
    </div>
  )

  const counts   = data?.alert_counts || {}
  const modeIsLstm = data?.mode === 'lstm'

  return (
    <div className="page">

      {/* ── Header ────────────────────────────────────────── */}
      <div style={{ display:'flex', alignItems:'flex-start', justifyContent:'space-between', marginBottom:28 }}>
        <div>
          <h1 className="page-title">Prédiction des Pannes</h1>
          <p className="page-subtitle">
            LSTM — 28h d'historique → 2 semaines de prédiction (2016 pas × 10 min)
          </p>
        </div>
        <div style={{ background: modeIsLstm ? 'rgba(34,197,94,0.12)' : 'rgba(245,166,35,0.12)',
                      border:`1px solid ${modeIsLstm ? 'rgba(34,197,94,0.3)' : 'rgba(245,166,35,0.3)'}`,
                      borderRadius:99, padding:'8px 18px', display:'flex', alignItems:'center', gap:7 }}>
          <span style={{ width:8, height:8, borderRadius:'50%',
                         background: modeIsLstm ? '#22c55e' : '#f5a623', display:'inline-block' }} />
          <span style={{ fontSize:13, fontWeight:700, color: modeIsLstm ? '#22c55e' : '#f5a623' }}>
            {modeIsLstm ? 'Modèle LSTM entraîné' : 'Mode simulation'}
          </span>
        </div>
      </div>

      {/* ── Stats rapides ─────────────────────────────────── */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:14, marginBottom:28 }}>
        {[
          { label:'Capteurs analysés',    value: data?.sensor_predictions?.length || 0, color:'#3b82f6' },
          { label:'Dépassements seuil MAX', value: counts.exceeds_max || 0,  color: counts.exceeds_max ? '#ef4444' : '#22c55e' },
          { label:'Dépassements seuil MIN', value: counts.exceeds_min || 0,  color: counts.exceeds_min ? '#ef4444' : '#22c55e' },
          { label:'Capteurs défaillants',  value: counts.faulty_sensors || 0, color: counts.faulty_sensors ? '#f59e0b' : '#22c55e' },
        ].map(({ label, value, color }) => (
          <div key={label} className="stat-card">
            <div className="stat-value" style={{ color }}>{value}</div>
            <div className="stat-label">{label}</div>
          </div>
        ))}
      </div>

      {/* ── Onglets ───────────────────────────────────────── */}
      <div style={{ display:'flex', gap:4, marginBottom:24, borderBottom:'1px solid rgba(34,197,94,0.1)' }}>
        {[
          { key:'sensors', label:'Graphiques capteurs' },
          { key:'alerts',  label:`Alertes (${counts.total || 0})` },
        ].map(({ key, label }) => (
          <button key={key} onClick={() => setTab(key)}
            style={{ background:'none', border:'none', cursor:'pointer',
                     padding:'10px 20px', fontSize:14, fontWeight:700,
                     color: tab === key ? '#22c55e' : 'rgba(240,255,244,0.4)',
                     borderBottom: tab === key ? '2px solid #22c55e' : '2px solid transparent',
                     transition:'all 0.2s' }}>
            {label}
          </button>
        ))}
      </div>

      {/* ── Onglet 1 : Graphiques par capteur ─────────────── */}
      {tab === 'sensors' && (
        !data?.sensor_predictions?.length
          ? <div style={{ textAlign:'center', padding:'60px 0', color:'var(--text-muted)' }}>
              <div style={{ fontSize:32, marginBottom:12 }}>📁</div>
              <div style={{ marginBottom:16, fontSize:14 }}>Aucune donnée disponible</div>
              <button onClick={() => navigate('/files')} className="btn btn-primary">
                Uploader des fichiers →
              </button>
            </div>
          : data.sensor_predictions.map((s, i) => (
              <SensorAccordion
                key={s.sensor}
                sensorData={s}
                historicalData={data.historical_data}
                bounds={data.sensor_bounds?.[s.sensor]}
                defaultOpen={i === 0}
              />
            ))
      )}

      {/* ── Onglet 2 : 3 catégories d'alertes ─────────────── */}
      {tab === 'alerts' && (
        <div>
          {/* Catégorie 1 : Dépassement seuil MAX */}
          <AlertCard
            icon="🔴"
            title="Capteurs dépassant le seuil MAXIMUM"
            color="#ef4444"
            items={data?.exceeds_max || []}
            emptyMsg="Aucun capteur ne dépasse le seuil maximum sur les 28h prédites."
            renderItem={item => (
              <>
                <span style={{ fontWeight:700, color:'#f0fff4', fontSize:15, minWidth:200 }}>
                  {item.label}
                </span>
                <span style={{ fontSize:13, color:'#ef4444', fontWeight:700 }}>
                  Pic prédit : {item.peak_value} {item.unit}
                </span>
                <span style={{ fontSize:12, color:'rgba(240,255,244,0.5)' }}>
                  Seuil alarme : {item.alarm} {item.unit}
                </span>
                <span style={{ fontSize:12, color:'rgba(240,255,244,0.5)' }}>
                  {item.pct_above}% du temps en dépassement
                </span>
                {item.pre_alert && (
                  <span style={{ fontSize:11, color:'#f59e0b', background:'rgba(245,158,11,0.1)',
                                 border:'1px solid rgba(245,158,11,0.3)', borderRadius:99,
                                 padding:'2px 8px' }}>Pré-alerte</span>
                )}
                <button
                  onClick={() => navigate(`/troubleshooting/${item.fault_type?.replace(/ /g, '-')}`)}
                  style={{ marginLeft:'auto', fontSize:12, color:'#f5a623', background:'none',
                           border:'none', cursor:'pointer', textDecoration:'underline' }}>
                  Voir causes →
                </button>
              </>
            )}
          />

          {/* Catégorie 2 : Dépassement seuil MIN */}
          <AlertCard
            icon="🟠"
            title="Capteurs dépassant le seuil MINIMUM"
            color="#f59e0b"
            items={data?.exceeds_min || []}
            emptyMsg="Aucun capteur ne descend sous le seuil minimum sur les 28h prédites."
            renderItem={item => (
              <>
                <span style={{ fontWeight:700, color:'#f0fff4', fontSize:15, minWidth:200 }}>
                  {item.label}
                </span>
                <span style={{ fontSize:13, color:'#f59e0b', fontWeight:700 }}>
                  Creux prédit : {item.trough_value} {item.unit}
                </span>
                <span style={{ fontSize:12, color:'rgba(240,255,244,0.5)' }}>
                  Seuil alarme : {item.alarm} {item.unit}
                </span>
                <span style={{ fontSize:12, color:'rgba(240,255,244,0.5)' }}>
                  {item.pct_below}% du temps en dépassement
                </span>
                {item.pre_alert && (
                  <span style={{ fontSize:11, color:'#f59e0b', background:'rgba(245,158,11,0.1)',
                                 border:'1px solid rgba(245,158,11,0.3)', borderRadius:99,
                                 padding:'2px 8px' }}>Pré-alerte</span>
                )}
                <button
                  onClick={() => navigate(`/troubleshooting/${item.fault_type?.replace(/ /g, '-')}`)}
                  style={{ marginLeft:'auto', fontSize:12, color:'#f5a623', background:'none',
                           border:'none', cursor:'pointer', textDecoration:'underline' }}>
                  Voir causes →
                </button>
              </>
            )}
          />

          {/* Catégorie 3 : Défauts électroniques capteurs */}
          <AlertCard
            icon="⚫"
            title="Capteurs présentant des défauts"
            color="#6b7280"
            items={data?.faulty_sensors || []}
            emptyMsg="Aucun capteur défaillant détecté — toutes les données sont valides."
            renderItem={item => (
              <>
                <span style={{ fontWeight:700, color:'#f0fff4', fontSize:15, minWidth:200 }}>
                  {item.label}
                </span>
                <span style={{ fontSize:13, color:'#6b7280', fontWeight:700 }}>
                  {item.fault_pct}% de données aberrantes
                </span>
                {item.nan_count > 0 && (
                  <span style={{ fontSize:12, color:'rgba(240,255,244,0.5)' }}>
                    {item.nan_count} valeurs manquantes (NaN)
                  </span>
                )}
                {item.fault_count > 0 && (
                  <span style={{ fontSize:12, color:'rgba(240,255,244,0.5)' }}>
                    {item.fault_count} valeurs impossibles
                  </span>
                )}
                {item.fault_values?.length > 0 && (
                  <span style={{ fontSize:11, color:'#6b7280', fontFamily:'monospace',
                                 background:'rgba(107,114,128,0.1)', padding:'2px 8px',
                                 borderRadius:4 }}>
                    Codes : {item.fault_values.join(', ')}
                  </span>
                )}
              </>
            )}
          />
        </div>
      )}

    </div>
  )
}
