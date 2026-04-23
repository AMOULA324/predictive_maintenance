// ============================================================
// services/api.js - Fonctions pour appeler le backend FastAPI
// ============================================================

const BASE_URL = '/api'  // Le proxy Vite redirige vers http://localhost:8000

// ── Upload de fichiers ──────────────────────────────────────
export async function uploadFiles(files) {
  const formData = new FormData()
  for (const file of files) {
    formData.append('files', file)
  }
  const res = await fetch(`${BASE_URL}/upload/`, { method: 'POST', body: formData })
  if (!res.ok) throw new Error(`Erreur upload: ${res.status}`)
  return res.json()
}

// ── Analyse des défauts ─────────────────────────────────────
export async function getDefauts() {
  const res = await fetch(`${BASE_URL}/defaut/analyze`)
  if (!res.ok) throw new Error(`Erreur défauts: ${res.status}`)
  return res.json()
}

export async function getSensorDetail(sensorName) {
  const encoded = encodeURIComponent(sensorName)
  const res = await fetch(`${BASE_URL}/defaut/sensor/${encoded}`)
  if (!res.ok) throw new Error(`Erreur capteur: ${res.status}`)
  return res.json()
}

// ── Prédiction ──────────────────────────────────────────────
export async function runPrediction() {
  const res = await fetch(`${BASE_URL}/prediction/run`)
  if (!res.ok) throw new Error(`Erreur prédiction: ${res.status}`)
  return res.json()
}

// ── Santé de l'engin ────────────────────────────────────────
export async function getEngineHealth() {
  const res = await fetch(`${BASE_URL}/health/`)
  if (!res.ok) throw new Error(`Erreur santé: ${res.status}`)
  return res.json()
}

// ── Troubleshooting ─────────────────────────────────────────
export async function getTroubleshooting(faultType) {
  const encoded = encodeURIComponent(faultType)
  const res = await fetch(`${BASE_URL}/sensors/troubleshooting/${encoded}`)
  if (!res.ok) throw new Error(`Erreur troubleshooting: ${res.status}`)
  return res.json()
}

// ── Codes anomalies ─────────────────────────────────────
export async function getCodesSummary() {
  const res = await fetch(`${BASE_URL}/codes/summary`)
  if (!res.ok) throw new Error(`Erreur codes: ${res.status}`)
  return res.json()
}

export async function getCodes(engin, severity = null) {
  const qs = severity ? `?severity=${severity}&limit=200` : '?limit=200'
  const res = await fetch(`${BASE_URL}/codes/${engin}${qs}`)
  if (!res.ok) throw new Error(`Erreur codes: ${res.status}`)
  return res.json()
}

export async function getCodesTimeline(engin) {
  const res = await fetch(`${BASE_URL}/codes/${engin}/timeline`)
  if (!res.ok) throw new Error(`Erreur timeline: ${res.status}`)
  return res.json()
}
