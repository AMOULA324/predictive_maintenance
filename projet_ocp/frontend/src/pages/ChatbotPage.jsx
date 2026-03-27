// ============================================================
// pages/ChatbotPage.jsx
// DIAG-994F — Assistant IA de diagnostic maintenance
// Utilise l'API Anthropic directement depuis le frontend
// ============================================================

import React, { useState, useRef, useEffect } from 'react'

// ── Système prompt embarqué ──────────────────────────────
const SYSTEM_PROMPT = `Tu es DIAG-994F, un assistant expert en maintenance prédictive et diagnostic de la chargeuse sur pneus CAT 994F de l'OCP (Office Chérifien des Phosphates).

## TON RÔLE
- Aider les techniciens à identifier les causes probables d'une panne
- Proposer des actions de vérification structurées par priorité
- Interpréter les codes de défaut VIMS, ADEM et Transmission
- Orienter vers les bons schémas électriques (RENR6322) et hydrauliques (RENR6320)

## RÈGLES
- Réponds TOUJOURS en français
- Sois concis et professionnel (langage technicien terrain)
- Structure : Symptôme → Causes probables → Actions de vérification
- Cite les références (CID, FMI, schéma) quand pertinent
- Priorité : P1=critique/arrêt, P2=urgent/surveillance, P3=préventif

---
## BASE DE CONNAISSANCES CAT 994F

### MODULES ECM
- MID 036 : ADEM moteur | MID 049 : VIMS | MID 081 : Transmission | MID 082 : Godet

### CODES FMI
FMI 0=au-dessus plage | FMI 1=en dessous plage | FMI 2=erratique | FMI 3=court-circuit haut | FMI 4=court-circuit bas | FMI 5=circuit ouvert | FMI 6=circuit masse | FMI 7=mécanique | FMI 12=composant défectueux | FMI 13=hors calibration

### CAPTEURS CRITIQUES (ADEM MID 036)
- CID 110 : Temp. refroidissement (>107°C = E017 alerte) — pos.39 moteur
- CID 100/542 : Pression huile moteur (<241/<207 kPa = E100) — pos.25/29
- CID 190 : Régime moteur (>2100 rpm = E190 survitesse) — pos.18
- CID 827/828 : Temp. échappement G/D (>700°C = E021) — pos.42/58
- CID 101 : Pression carter (positive = fuite) — pos.52
- CID 273 : Pression sortie turbo — pos.38

### CAPTEURS VIMS (MID 049)
- CID 0075 : Temp. huile direction | CID 0436 : Pression convertisseur
- CID 0600 : Temp. huile hydraulique (>100°C alerte)
- CID 0425/0426 : Pression frein avant/arrière
- CID 0427/0428 : Temp. essieu avant/arrière
- CID 0429 : Pression pompe principale direction
- CID 0849 : Pression air système

### ÉVÉNEMENTS VIMS
E017=surchauffe refroidissement | E100=basse pression huile | E101=haute pression carter | E190=survitesse | E021=surchauffe échappement | E272=restriction air | E073/E074=filtre huile colmaté | E035=perte débit refroidissement

### TRANSMISSION (MID 081)
- Solénoïdes CL1-CL5 : résistance 8.1-8.22Ω (147-5399)
- Solénoïde impeller : 6.75-8.75Ω (217-2708) — CID 0603
- Solénoïde lockup : 8.3-9.1Ω (216-5342) — CID 0679
- Capteurs vitesse sortie : 1000-1200Ω (196-1185) — CID 0672/0673

### HYDRAULIQUE DIRECTION (RENR6320 Vol.1)
- 3 pompes direction, pression nominale 30 000 kPa
- Taps pression : (CC) pompe gauche, (DD) droite, (EE) refroidissement
- Accumulateurs freins : 8960 ± 537 kPa
- Frein parking : 6890 ± 345 kPa (switch 174-4312)

### HYDRAULIQUE GODET (RENR6320 Vol.2)
- 4 pompes : 2 fixes (G/D) + 1 variable + 1 fixe centre
- Taps : (CC)-(FF) pompes fixes, (JJ) tête vérin levage, (HH) tête vérin godet
- Temp. huile hydraulique : CID 0600, seuil >100°C

### PANNES FRÉQUENTES + CAUSES
**Surchauffe moteur :**
1. Niveau liquide bas (check voyant radiateur) 2. Thermostat bloqué 3. Radiateur colmaté 4. Pompe à eau défectueuse 5. Joint culasse percé

**Basse pression huile :**
1. Niveau bas (switch J-17 pos.26) 2. Filtre colmaté (E073 simultané?) 3. Pompe à huile usée 4. Fuite interne

**Direction dure :**
1. Niveau huile direction bas (tank 248-2583) 2. Filtre case drain colmaté (CID G444/G445 FMI 7) 3. Pression pompe basse (test tap CC/DD) 4. Valve direction 154-5236 défectueuse

**Frein mou / accumulation lente :**
1. Pompe frein (102-4226) défectueuse 2. Fuite accumulateur 3. Valve frein service (247-1295) usée

### LECTURE CODES VIMS (clavier pos. G-7 cabine)
- "ELIST" (35478) = liste des événements actifs
- "ESTAT" (37828) = statistiques événements
- "MSTAT" (67828) = état machine complet
- "TEST" (8378) = auto-test système

---
## FORMAT DE RÉPONSE STANDARD

**🔍 ANALYSE**
[Identification du problème]

**⚠️ CAUSES PROBABLES** (ordre de fréquence)
1. [Cause principale] → [Action P1]
2. [Cause secondaire] → [Action P2]
3. [Cause tertiaire] → [Action P3]

**🔧 VÉRIFICATIONS**
- [ ] Étape 1 : [Action concrète + référence schéma]
- [ ] Étape 2 : ...

**📋 CODES CONCERNÉS**
CID/FMI ou Événement VIMS

**🎯 PRIORITÉ : P1 / P2 / P3**`

// ── Suggestions rapides ──────────────────────────────────
const SUGGESTIONS = [
  { icon: '🌡️', text: 'Moteur surchauffe, temp >105°C' },
  { icon: '⚠️', text: 'Code E100 basse pression huile' },
  { icon: '🔴', text: 'Direction dure, effort volant élevé' },
  { icon: '💧', text: 'Fuite hydraulique côté godet' },
  { icon: '⚙️', text: 'Vibrations anormales moteur ralenti' },
  { icon: '🛑', text: 'Frein parking ne se relâche pas' },
  { icon: '📟', text: 'Code CID 603 FMI 1 transmission' },
  { icon: '🚨', text: 'Comment lire les codes VIMS ?' },
]

// ── Composant message ────────────────────────────────────
function Message({ msg }) {
  const isUser = msg.role === 'user'
  const isThinking = msg.thinking

  if (isThinking) {
    return (
      <div style={{ display:'flex', justifyContent:'flex-start', marginBottom:16 }}>
        <div style={{ background:'#111318', border:'1px solid rgba(255,255,255,0.07)', borderRadius:12, padding:'12px 18px', maxWidth:'70%', display:'flex', gap:6, alignItems:'center' }}>
          {[0,1,2].map(i => (
            <div key={i} style={{ width:6, height:6, borderRadius:'50%', background:'#f5a623', animation:`bounce 1.2s ${i*0.2}s infinite ease-in-out` }} />
          ))}
          <span style={{ fontSize:12, color:'#4a5568', marginLeft:6 }}>Analyse en cours...</span>
        </div>
      </div>
    )
  }

  return (
    <div style={{ display:'flex', justifyContent: isUser ? 'flex-end' : 'flex-start', marginBottom:16 }}>
      {!isUser && (
        <div style={{ width:32, height:32, borderRadius:8, background:'linear-gradient(135deg,#f5a623,#c47d0e)', display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0, marginRight:10, marginTop:2, fontSize:14 }}>
          🤖
        </div>
      )}
      <div style={{
        maxWidth: isUser ? '70%' : '85%',
        background: isUser ? 'linear-gradient(135deg,rgba(245,166,35,0.15),rgba(196,125,14,0.15))' : '#111318',
        border: isUser ? '1px solid rgba(245,166,35,0.3)' : '1px solid rgba(255,255,255,0.07)',
        borderRadius: isUser ? '12px 12px 4px 12px' : '12px 12px 12px 4px',
        padding:'12px 16px',
      }}>
        <div style={{ fontSize:14, color: isUser ? '#f0f2f7' : '#c9d1e0', lineHeight:1.7, whiteSpace:'pre-wrap' }}>
          <FormattedMessage content={msg.content} />
        </div>
        <div style={{ fontSize:10, color:'#4a5568', marginTop:6, textAlign: isUser ? 'right' : 'left' }}>
          {msg.time}
        </div>
      </div>
      {isUser && (
        <div style={{ width:32, height:32, borderRadius:8, background:'rgba(255,255,255,0.08)', display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0, marginLeft:10, marginTop:2, fontSize:14 }}>
          👷
        </div>
      )}
    </div>
  )
}

// ── Formatage du texte markdown simple ───────────────────
function FormattedMessage({ content }) {
  if (!content) return null
  const lines = content.split('\n')
  return (
    <>
      {lines.map((line, i) => {
        if (line.startsWith('**') && line.endsWith('**')) {
          return <div key={i} style={{ fontWeight:600, color:'#f5a623', margin:'8px 0 4px', fontFamily:'Syne,sans-serif', fontSize:13 }}>{line.replace(/\*\*/g,'')}</div>
        }
        if (line.match(/^\*\*.*\*\*/)) {
          return <div key={i} style={{ margin:'6px 0' }} dangerouslySetInnerHTML={{ __html: line.replace(/\*\*(.*?)\*\*/g,'<strong style="color:#f0f2f7">$1</strong>') }} />
        }
        if (line.startsWith('- [ ]') || line.startsWith('- [x]')) {
          return (
            <div key={i} style={{ display:'flex', alignItems:'flex-start', gap:8, margin:'3px 0' }}>
              <span style={{ marginTop:2, fontSize:12, color: line.includes('[x]') ? '#22c55e' : '#4a5568' }}>
                {line.includes('[x]') ? '✓' : '☐'}
              </span>
              <span>{line.replace(/- \[.\] /, '')}</span>
            </div>
          )
        }
        if (line.match(/^\d+\./)) {
          const num = line.match(/^(\d+)\./)[1]
          return (
            <div key={i} style={{ display:'flex', gap:10, margin:'3px 0', alignItems:'flex-start' }}>
              <span style={{ background:'rgba(245,166,35,0.2)', color:'#f5a623', borderRadius:4, padding:'1px 6px', fontSize:11, fontWeight:700, flexShrink:0, marginTop:2 }}>{num}</span>
              <span>{line.replace(/^\d+\.\s*/, '')}</span>
            </div>
          )
        }
        if (line.startsWith('- ')) {
          return <div key={i} style={{ paddingLeft:16, margin:'2px 0', borderLeft:'2px solid rgba(245,166,35,0.2)', color:'#8892a4' }}>{line.slice(2)}</div>
        }
        if (line === '---') return <hr key={i} style={{ border:'none', borderTop:'1px solid rgba(255,255,255,0.07)', margin:'10px 0' }} />
        if (line === '') return <div key={i} style={{ height:4 }} />
        return <div key={i}>{line}</div>
      })}
    </>
  )
}

// ── Page principale ──────────────────────────────────────
export default function ChatbotPage() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: `Bonjour technicien ! Je suis **DIAG-994F**, votre assistant de diagnostic pour la chargeuse CAT 994F.

Je peux vous aider à :
- 🔍 Analyser les symptômes de pannes
- 📟 Interpréter les codes VIMS, ADEM et Transmission
- 🔧 Proposer des actions de vérification
- 📐 Vous orienter vers les schémas électriques et hydrauliques

**Décrivez le symptôme observé** ou choisissez une suggestion ci-dessous.`,
      time: new Date().toLocaleTimeString('fr-FR', { hour:'2-digit', minute:'2-digit' })
    }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const bottomRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  async function sendMessage(text) {
    const userText = text || input.trim()
    if (!userText || loading) return

    const now = new Date().toLocaleTimeString('fr-FR', { hour:'2-digit', minute:'2-digit' })
    const newUserMsg = { role:'user', content: userText, time: now }
    const thinkingMsg = { role:'assistant', thinking: true, time: '' }

    setMessages(prev => [...prev, newUserMsg, thinkingMsg])
    setInput('')
    setLoading(true)
    setError(null)

    // Historique pour l'API (sans les messages thinking)
    const history = [...messages.filter(m => !m.thinking), newUserMsg].map(m => ({
      role: m.role,
      content: m.content
    }))

    try {
      const response = await fetch('https://api.anthropic.com/v1/messages', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model: 'claude-sonnet-4-20250514',
          max_tokens: 1000,
          system: SYSTEM_PROMPT,
          messages: history,
        })
      })

      if (!response.ok) throw new Error(`API Error: ${response.status}`)
      const data = await response.json()
      const assistantText = data.content?.[0]?.text || 'Désolé, je n\'ai pas pu analyser votre demande.'

      setMessages(prev => [
        ...prev.filter(m => !m.thinking),
        {
          role: 'assistant',
          content: assistantText,
          time: new Date().toLocaleTimeString('fr-FR', { hour:'2-digit', minute:'2-digit' })
        }
      ])
    } catch (err) {
      setMessages(prev => prev.filter(m => !m.thinking))
      setError('Erreur de connexion au service IA. Vérifiez votre connexion.')
    } finally {
      setLoading(false)
      setTimeout(() => inputRef.current?.focus(), 100)
    }
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  return (
    <div style={{ display:'flex', flexDirection:'column', height:'calc(100vh - 62px)', background:'#0a0c10' }}>
      <style>{`
        @keyframes bounce { 0%,80%,100%{transform:scale(0.6);opacity:.4} 40%{transform:scale(1);opacity:1} }
        .msg-input:focus { outline:none; border-color: rgba(245,166,35,0.5) !important; }
        .send-btn:hover:not(:disabled) { background: #ffb94a !important; box-shadow: 0 0 20px rgba(245,166,35,0.4); transform: translateY(-1px); }
        .sugg-btn:hover { background: rgba(245,166,35,0.12) !important; border-color: rgba(245,166,35,0.35) !important; color: #f5a623 !important; }
      `}</style>

      {/* Header */}
      <div style={{ padding:'16px 24px', borderBottom:'1px solid rgba(255,255,255,0.07)', background:'#0d0f14', display:'flex', alignItems:'center', justifyContent:'space-between', flexShrink:0 }}>
        <div style={{ display:'flex', alignItems:'center', gap:12 }}>
          <div style={{ width:40, height:40, borderRadius:10, background:'linear-gradient(135deg,#f5a623,#c47d0e)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:18, boxShadow:'0 0 16px rgba(245,166,35,0.3)' }}>
            🤖
          </div>
          <div>
            <div style={{ fontFamily:'Syne,sans-serif', fontSize:16, fontWeight:700, color:'#f0f2f7' }}>DIAG-994F</div>
            <div style={{ fontSize:11, color:'#8892a4', display:'flex', alignItems:'center', gap:5 }}>
              <span style={{ width:6, height:6, borderRadius:'50%', background:'#22c55e', display:'inline-block', boxShadow:'0 0 5px #22c55e', animation:'bounce 2s infinite' }} />
              Assistant diagnostic CAT 994F — Base technique RENR6320 / RENR6322
            </div>
          </div>
        </div>
        <div style={{ display:'flex', gap:8 }}>
          {['VIMS', 'ADEM', 'Hydraulique'].map(tag => (
            <span key={tag} style={{ background:'rgba(245,166,35,0.08)', border:'1px solid rgba(245,166,35,0.2)', color:'#c9a25a', borderRadius:99, padding:'3px 10px', fontSize:10, fontWeight:600 }}>{tag}</span>
          ))}
        </div>
      </div>

      {/* Zone messages */}
      <div style={{ flex:1, overflowY:'auto', padding:'20px 24px' }}>
        {messages.map((msg, i) => <Message key={i} msg={msg} />)}
        <div ref={bottomRef} />
      </div>

      {/* Suggestions */}
      {messages.length <= 1 && (
        <div style={{ padding:'0 24px 12px', display:'flex', flexWrap:'wrap', gap:8, flexShrink:0 }}>
          {SUGGESTIONS.map((s, i) => (
            <button key={i} className="sugg-btn" onClick={() => sendMessage(s.text)}
              style={{ background:'rgba(255,255,255,0.03)', border:'1px solid rgba(255,255,255,0.09)', borderRadius:8, padding:'7px 12px', fontSize:12, color:'#8892a4', cursor:'pointer', display:'flex', alignItems:'center', gap:6, transition:'all 0.2s', fontFamily:'Inter,sans-serif' }}>
              <span>{s.icon}</span>{s.text}
            </button>
          ))}
        </div>
      )}

      {/* Erreur */}
      {error && (
        <div style={{ margin:'0 24px 8px', background:'rgba(239,68,68,0.08)', border:'1px solid rgba(239,68,68,0.25)', borderRadius:8, padding:'8px 14px', fontSize:13, color:'#fca5a5', flexShrink:0 }}>
          ⚠️ {error}
        </div>
      )}

      {/* Zone de saisie */}
      <div style={{ padding:'12px 24px 20px', borderTop:'1px solid rgba(255,255,255,0.07)', background:'#0d0f14', flexShrink:0 }}>
        <div style={{ display:'flex', gap:10, alignItems:'flex-end', background:'#111318', border:'1px solid rgba(255,255,255,0.1)', borderRadius:12, padding:'10px 14px', transition:'border-color 0.2s' }}>
          <textarea
            ref={inputRef}
            className="msg-input"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Décrivez le symptôme ou la panne observée... (Ex: moteur en surchauffe, code E100, direction dure...)"
            disabled={loading}
            rows={1}
            style={{
              flex:1, background:'transparent', border:'none', color:'#f0f2f7', fontSize:14, resize:'none', fontFamily:'Inter,sans-serif', lineHeight:1.5, maxHeight:120, overflowY:'auto',
              outline:'none', padding:0,
            }}
            onInput={e => {
              e.target.style.height = 'auto'
              e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px'
            }}
          />
          <button
            className="send-btn"
            onClick={() => sendMessage()}
            disabled={loading || !input.trim()}
            style={{
              background: input.trim() && !loading ? 'linear-gradient(135deg,#f5a623,#c47d0e)' : 'rgba(255,255,255,0.05)',
              border:'none', borderRadius:8, width:36, height:36, display:'flex', alignItems:'center', justifyContent:'center',
              cursor: input.trim() && !loading ? 'pointer' : 'not-allowed', flexShrink:0, fontSize:16, transition:'all 0.2s',
              color: input.trim() && !loading ? '#0a0c10' : '#4a5568',
            }}>
            {loading ? '⏳' : '↑'}
          </button>
        </div>
        <div style={{ textAlign:'center', fontSize:11, color:'#4a5568', marginTop:8 }}>
          Base documentaire : RENR6322 (électrique) • RENR6320 (hydraulique) • Codes VIMS/ADEM/ETC — OCP Maintenance 994F
        </div>
      </div>
    </div>
  )
}
