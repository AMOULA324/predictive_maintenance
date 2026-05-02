import { useState, useEffect } from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ReferenceLine, ResponsiveContainer
} from 'recharts'
import { runPrediction } from '../services/api'

// ── Tooltip personnalisé ──────────────────────────────────────
const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div style={{ background:'#051008', border:'1px solid rgba(34,197,94,0.2)', borderRadius:8, padding:'8px 14px', fontSize:12 }}>
      <div style={{ color:'rgba(240,255,244,0.5)', marginBottom:5 }}>{label}</div>
      {payload.map((p, i) => (
        <div key={i} style={{ color:p.color, fontWeight:700 }}>
          {p.name}: {typeof p.value === 'number' ? p.value.toFixed(3) : p.value}
        </div>
      ))}
    </div>
  )
}

// ── Graphique probabilité de panne ────────────────────────────
function ProbaChart({ points, seuil }) {
  const data = points.map(p => ({
    date:  String(p.date || '').slice(5, 16),
    proba: p.proba ?? null,
  }))

  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(34,197,94,0.06)" />
        <XAxis dataKey="date" tick={{ fill:'rgba(240,255,244,0.3)', fontSize:9 }}
          interval={Math.floor(data.length / 8)} axisLine={false} tickLine={false} />
        <YAxis domain={[0, 1]} tick={{ fill:'rgba(240,255,244,0.3)', fontSize:9 }}
          axisLine={false} tickLine={false} tickFormatter={v => `${(v*100).toFixed(0)}%`} />
        <Tooltip content={<CustomTooltip />} />
        <ReferenceLine y={seuil} stroke="#f59e0b" strokeDasharray="5 3"
          label={{ value:`Seuil ${(seuil*100).toFixed(0)}%`, position:'right', fontSize:9, fill:'#f59e0b' }} />
        <Line type="monotone" dataKey="proba" stroke="#ef4444" dot={false}
          strokeWidth={2} name="Probabilité panne" connectNulls />
      </LineChart>
    </ResponsiveContainer>
  )
}

// ── Graphique capteur ─────────────────────────────────────────
function SensorChart({ col, points, bounds }) {
  const cfg = bounds?.[col]
  const data = points.map(p => ({
    date:  String(p.date || '').slice(5, 16),
    value: p[col] ?? null,
  }))

  const alarmColor  = '#ef4444'
  const normalColor = '#f59e0b'

  return (
    <ResponsiveContainer width="100%" height={180}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(34,197,94,0.06)" />
        <XAxis dataKey="date" tick={{ fill:'rgba(240,255,244,0.25)', fontSize:9 }}
          interval={Math.floor(data.length / 6)} axisLine={false} tickLine={false} />
        <YAxis tick={{ fill:'rgba(240,255,244,0.25)', fontSize:9 }}
          axisLine={false} tickLine={false} />
        <Tooltip content={<CustomTooltip />} />
        {cfg?.alarm && (
          <ReferenceLine y={cfg.alarm} stroke={alarmColor} strokeDasharray="5 3" strokeOpacity={0.7}
            label={{ value:`Alarme ${cfg.alarm}`, position:'right', fontSize:9, fill:alarmColor }} />
        )}
        {cfg?.max_normal && cfg?.alarm_dir === 'max' && (
          <ReferenceLine y={cfg.max_normal} stroke={normalColor} strokeDasharray="3 3" strokeOpacity={0.5}
            label={{ value:`Normal max`, position:'right', fontSize:9, fill:normalColor }} />
        )}
        {cfg?.min_normal && cfg?.alarm_dir === 'min' && (
          <ReferenceLine y={cfg.min_normal} stroke={normalColor} strokeDasharray="3 3" strokeOpacity={0.5}
            label={{ value:`Normal min`, position:'right', fontSize:9, fill:normalColor }} />
        )}
        <Line type="monotone" dataKey="value" stroke="#22c55e" dot={false}
          strokeWidth={1.5} name={cfg?.label || col} connectNulls />
      </LineChart>
    </ResponsiveContainer>
  )
}

// ── Accordéon capteur ─────────────────────────────────────────
function SensorAccordion({ col, points, bounds, defaultOpen }) {
  const [open, setOpen] = useState(defaultOpen)
  const cfg = bounds?.[col]

  return (
    <div className="accordion" style={{ borderColor: open ? 'rgba(34,197,94,0.25)' : undefined, marginBottom:8 }}>
      <div className="accordion-header" onClick={() => setOpen(o => !o)}>
        <div style={{ display:'flex', alignItems:'center', gap:12 }}>
          <div style={{ width:4, height:26, background: open ? '#22c55e' : 'rgba(34,197,94,0.3)', borderRadius:99, transition:'background 0.2s' }} />
          <span style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:18, fontWeight:800, color:'#f0fff4' }}>
            {cfg?.label || col}
          </span>
          {cfg?.unit && <span style={{ fontSize:12, color:'rgba(240,255,244,0.4)' }}>({cfg.unit})</span>}
        </div>
        <span style={{ color: open ? '#22c55e' : 'rgba(240,255,244,0.4)', fontSize:20,
                       transform: open ? 'rotate(180deg)' : 'none', display:'inline-block', transition:'all 0.2s' }}>▲</span>
      </div>
      {open && (
        <div className="accordion-body" style={{ paddingTop:16 }}>
          <SensorChart col={col} points={points} bounds={bounds} />
        </div>
      )}
    </div>
  )
}

// ─────────────────────────────────────────────────────────────
// PAGE PRINCIPALE
// ─────────────────────────────────────────────────────────────
const SENSOR_COLS = ['Regime_moteur','Pression_huile','Temp_refroid','Regime_conv','Temp_conv','Temp_huile_dir']

export default function PredictionPage() {
  const [data,    setData]    = useState(null)
  const [loading, setLoading] = useState(true)
  const [error,   setError]   = useState(null)
  const [tab,     setTab]     = useState('proba')   // 'proba' | 'sensors'

  useEffect(() => {
    runPrediction()
      .then(r => setData(r))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div style={{ display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', minHeight:'60vh', gap:16 }}>
      <div className="spinner" />
      <span style={{ fontSize:14, color:'var(--text-secondary)' }}>Calcul de la prédiction LSTM en cours...</span>
    </div>
  )

  if (error) return (
    <div className="page" style={{ textAlign:'center' }}>
      <div style={{ fontSize:32, marginBottom:12 }}>⚠</div>
      <div style={{ color:'#fca5a5', marginBottom:8, fontWeight:600 }}>Erreur de prédiction</div>
      <div style={{ color:'var(--text-secondary)', fontSize:13, marginBottom:20 }}>{error}</div>
      <a href="/fichiers" className="btn btn-primary">Uploader un fichier →</a>
    </div>
  )

  const points  = data?.points || []
  const stats   = data?.statistiques || {}
  const seuil   = data?.seuil_decision ?? 0.5
  const alerte  = data?.alerte_active
  const proba   = data?.proba_recente ?? 0
  const info    = data?.model_info || {}

  const alertColor  = alerte ? '#ef4444' : '#22c55e'
  const alertBg     = alerte ? 'rgba(239,68,68,0.1)' : 'rgba(34,197,94,0.1)'
  const alertBorder = alerte ? 'rgba(239,68,68,0.3)' : 'rgba(34,197,94,0.3)'

  return (
    <div className="page">

      {/* ── Header ─────────────────────────────────────────── */}
      <div style={{ display:'flex', alignItems:'flex-start', justifyContent:'space-between', marginBottom:20 }}>
        <div>
          <h1 className="page-title">Prédiction des Pannes — LSTM</h1>
          <p className="page-subtitle">
            Fenêtre : {info.window_size} pas ({Math.round(info.window_size*2/60*10)/10}h) →
            Horizon : {info.horizon_steps} pas ({Math.round(info.horizon_steps*2)} min)
          </p>
        </div>
        <div style={{ background:'rgba(34,197,94,0.08)', border:'1px solid rgba(34,197,94,0.25)', borderRadius:99, padding:'8px 18px', fontSize:13, fontWeight:700, color:'#22c55e' }}>
          AUC {info.test_auc ? (info.test_auc*100).toFixed(1) : '--'}%
        </div>
      </div>

      {/* ── Bannière alerte ────────────────────────────────── */}
      <div style={{ background:alertBg, border:`1px solid ${alertBorder}`, borderRadius:14, padding:'20px 28px', marginBottom:24, display:'flex', alignItems:'center', gap:20 }}>
        <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:52, fontWeight:900, color:alertColor, lineHeight:1 }}>
          {(proba * 100).toFixed(1)}%
        </div>
        <div>
          <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:22, fontWeight:900, color:alertColor }}>
            {alerte ? 'PANNE PROBABLE' : 'SITUATION NORMALE'}
          </div>
          <div style={{ fontSize:13, color:'rgba(240,255,244,0.55)', marginTop:4 }}>
            Probabilité de panne dans les {data?.horizon_min} prochaines minutes
            {alerte ? ' — Intervention recommandée' : ' — Aucune action requise'}
          </div>
        </div>
        <div style={{ marginLeft:'auto', textAlign:'right' }}>
          <div style={{ fontSize:11, color:'var(--text-muted)' }}>Seuil de décision</div>
          <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:24, fontWeight:900, color:'#f59e0b' }}>
            {(seuil * 100).toFixed(0)}%
          </div>
        </div>
      </div>

      {/* ── Stats ─────────────────────────────────────────── */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:14, marginBottom:28 }}>
        {[
          { label:'Probabilité max',   value: `${((stats.proba_max||0)*100).toFixed(1)}%`, color: stats.proba_max >= seuil ? '#ef4444' : '#22c55e' },
          { label:'Probabilité moy.',  value: `${((stats.proba_mean||0)*100).toFixed(1)}%`, color:'rgba(240,255,244,0.7)' },
          { label:'Points en alerte',  value: stats.nb_alertes?.toLocaleString() || 0, color: stats.nb_alertes > 0 ? '#f59e0b' : '#22c55e' },
          { label:'% temps en alerte', value: `${stats.pct_alertes?.toFixed(1) || 0}%`, color: stats.pct_alertes > 5 ? '#ef4444' : '#22c55e' },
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
          { key:'proba',   label:'Probabilité de panne' },
          { key:'sensors', label:'Capteurs' },
        ].map(({ key, label }) => (
          <button key={key} onClick={() => setTab(key)}
            style={{ background:'none', border:'none', cursor:'pointer', padding:'10px 20px',
                     fontSize:14, fontWeight:700,
                     color: tab === key ? '#22c55e' : 'rgba(240,255,244,0.4)',
                     borderBottom: tab === key ? '2px solid #22c55e' : '2px solid transparent',
                     transition:'all 0.2s' }}>
            {label}
          </button>
        ))}
      </div>

      {/* ── Onglet 1 : Courbe probabilité ─────────────────── */}
      {tab === 'proba' && (
        <div className="card" style={{ padding:24 }}>
          <div style={{ fontSize:13, fontWeight:700, color:'rgba(240,255,244,0.6)', marginBottom:16 }}>
            Probabilité de panne dans les {data?.horizon_min} prochaines minutes
          </div>
          {points.length > 0
            ? <ProbaChart points={points} seuil={seuil} />
            : <div style={{ textAlign:'center', padding:'40px 0', color:'var(--text-muted)' }}>Aucune donnée</div>
          }
          <div style={{ marginTop:16, display:'flex', gap:20, fontSize:12, color:'var(--text-muted)' }}>
            <span style={{ display:'flex', alignItems:'center', gap:6 }}>
              <div style={{ width:24, height:2, background:'#ef4444' }} /> Probabilité panne
            </span>
            <span style={{ display:'flex', alignItems:'center', gap:6 }}>
              <div style={{ width:24, height:2, background:'#f59e0b', borderTop:'2px dashed #f59e0b' }} /> Seuil décision
            </span>
          </div>
        </div>
      )}

      {/* ── Onglet 2 : Capteurs ───────────────────────────── */}
      {tab === 'sensors' && points.length > 0 && (
        SENSOR_COLS.map((col, i) => (
          <SensorAccordion
            key={col}
            col={col}
            points={points}
            bounds={data?.sensor_bounds}
            defaultOpen={i === 0}
          />
        ))
      )}
      {tab === 'sensors' && points.length === 0 && (
        <div style={{ textAlign:'center', padding:'60px 0', color:'var(--text-muted)' }}>
          <div style={{ fontSize:32, marginBottom:12 }}>📁</div>
          <div>Aucune donnée disponible — uploadez un fichier d'abord.</div>
        </div>
      )}

    </div>
  )
}
