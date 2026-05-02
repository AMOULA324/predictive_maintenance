// ============================================================
// services/api.js — Appels vers le backend FastAPI
// BASE : /api  (proxy Vite → http://localhost:8000)
// ============================================================

const BASE_URL = '/api'

async function _get(path) {
  const res = await fetch(`${BASE_URL}${path}`)
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || `Erreur ${res.status}: ${path}`)
  }
  return res.json()
}

// ── Upload ──────────────────────────────────────────────────
export async function uploadFile(file) {
  const formData = new FormData()
  formData.append('file', file)
  const res = await fetch(`${BASE_URL}/upload`, { method: 'POST', body: formData })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || `Erreur upload: ${res.status}`)
  }
  return res.json()
}

export async function getUploadStatus() {
  return _get('/upload/status')
}

// ── Capteurs ────────────────────────────────────────────────
export async function getSensors() {
  return _get('/sensors')
}

export async function getSensorsData(maxPoints = 500) {
  return _get(`/sensors/data?max_points=${maxPoints}`)
}

export async function getSensorData(col, maxPoints = 500) {
  return _get(`/sensors/data/${col}?max_points=${maxPoints}`)
}

// ── Défauts ─────────────────────────────────────────────────
export async function getDefauts() {
  return _get('/defauts')
}

export async function getDefautsAnalyse() {
  return _get('/defauts/analyse')
}

export async function getDefautsEpisodes(anomalyLevel = 2) {
  return _get(`/defauts/episodes?anomaly_level=${anomalyLevel}`)
}

export async function getDefautCapteur(col) {
  return _get(`/defauts/capteur/${col}`)
}

// ── Santé ────────────────────────────────────────────────────
export async function getEngineHealth() {
  return _get('/health')
}

export async function getHealthCapteurs() {
  return _get('/health/capteurs')
}

export async function getHealthHistorique(fenetreH = 24) {
  return _get(`/health/historique?fenetre_h=${fenetreH}`)
}

// ── Prédiction ───────────────────────────────────────────────
export async function runPrediction() {
  return _get('/prediction')
}

export async function getPredictionStatus() {
  return _get('/prediction/status')
}

// ── Troubleshooting ──────────────────────────────────────────
export async function getTroubleshooting(faultKey) {
  return _get(`/troubleshooting/${encodeURIComponent(faultKey)}`)
}

export async function getAllTroubleshooting() {
  return _get('/troubleshooting')
}
