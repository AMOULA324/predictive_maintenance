import React, { useState, useEffect } from 'react'
import { NavLink, useLocation } from 'react-router-dom'

const NAV = [
  { to: '/fichiers',   label: 'Fichiers',    icon: '↑' },
  { to: '/prediction', label: 'Prédiction',  icon: '⊙' },
  { to: '/defaut',     label: 'Défauts',     icon: '△' },
  { to: '/resultats',  label: 'Résultats',   icon: '⊞' },
  { to: '/sante',      label: 'Santé Engin', icon: '🚛' },
]

export default function Navbar() {
  const location = useLocation()
  const [scrolled, setScrolled] = useState(false)
  useEffect(() => {
    const fn = () => setScrolled(window.scrollY > 10)
    window.addEventListener('scroll', fn)
    return () => window.removeEventListener('scroll', fn)
  }, [])

  return (
    <nav style={{
      position: 'sticky', top: 0, zIndex: 200,
      background: scrolled ? 'rgba(6,21,16,0.98)' : 'rgba(6,21,16,0.92)',
      backdropFilter: 'blur(24px)',
      borderBottom: '1px solid rgba(34,197,94,0.10)',
      transition: 'all 0.3s',
    }}>
      <div style={{ maxWidth:1200, margin:'0 auto', padding:'0 32px', display:'flex', alignItems:'center', height:66, gap:4 }}>
        {/* Logo */}
        <div style={{ display:'flex', alignItems:'center', gap:12, marginRight:20 }}>
          <div style={{ width:42, height:42, background:'#22c55e', borderRadius:10, display:'flex', alignItems:'center', justifyContent:'center', boxShadow:'0 0 20px rgba(34,197,94,0.35)' }}>
            <span style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:14, fontWeight:900, color:'#051a0a', letterSpacing:'0.5px' }}>OCP</span>
          </div>
          <div>
            <div style={{ fontFamily:'Barlow Condensed,sans-serif', fontSize:16, fontWeight:900, color:'#f0fff4', letterSpacing:'0.5px', lineHeight:1.1 }}>Maintenance 4.0</div>
            <div style={{ fontSize:9, color:'#22c55e', letterSpacing:'2px', fontWeight:700, textTransform:'uppercase' }}>Prédictive</div>
          </div>
        </div>

        <div style={{ width:1, height:26, background:'rgba(34,197,94,0.15)', marginRight:8 }} />

        {/* Nav links */}
        {NAV.map(({ to, label, icon }) => {
          const active = to === '/' ? location.pathname === '/' : location.pathname.startsWith(to)
          return (
            <NavLink key={to} to={to} style={{ textDecoration:'none' }}>
              <div style={{
                display:'flex', alignItems:'center', gap:7,
                padding:'8px 16px', borderRadius:8, fontSize:13,
                fontWeight: active ? 700 : 500,
                color: active ? '#051a0a' : 'rgba(240,255,244,0.65)',
                background: active ? '#22c55e' : 'transparent',
                border: active ? 'none' : '1px solid transparent',
                transition:'all 0.2s', cursor:'pointer',
                boxShadow: active ? '0 0 16px rgba(34,197,94,0.3)' : 'none',
              }}
              onMouseEnter={e => { if(!active){ e.currentTarget.style.color='#22c55e'; e.currentTarget.style.borderColor='rgba(34,197,94,0.25)' }}}
              onMouseLeave={e => { if(!active){ e.currentTarget.style.color='rgba(240,255,244,0.65)'; e.currentTarget.style.borderColor='transparent' }}}>
                <span style={{ fontSize:11 }}>{icon}</span>
                {label}
              </div>
            </NavLink>
          )
        })}

        <div style={{ marginLeft:'auto', display:'flex', alignItems:'center', gap:7 }}>
          <span style={{ width:7, height:7, borderRadius:'50%', background:'#22c55e', boxShadow:'0 0 8px #22c55e', display:'inline-block', animation:'pulse 2s infinite' }} />
          <span style={{ fontSize:11, color:'rgba(240,255,244,0.4)', fontWeight:500 }}>En ligne</span>
        </div>
      </div>
      <style>{`@keyframes pulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.5;transform:scale(0.85)}}`}</style>
    </nav>
  )
}
