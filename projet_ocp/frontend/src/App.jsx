import React from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Navbar from './components/Navbar'
import FilesPage from './pages/FilesPage'
import PredictionFilesPage from './pages/PredictionFilesPage'
import PredictionPage from './pages/PredictionPage'
import DefautPage from './pages/DefautPage'
import HealthPage from './pages/HealthPage'
import TroubleshootingPage from './pages/TroubleshootingPage'

export default function App() {
  return (
    <BrowserRouter>
      <Navbar />
      <main>
        <Routes>
          <Route path="/"                      element={<Navigate to="/fichiers" replace />} />
          <Route path="/fichiers"              element={<FilesPage />} />
          <Route path="/prediction"            element={<PredictionFilesPage />} />
          <Route path="/resultats"             element={<PredictionPage />} />
          <Route path="/defaut"                element={<DefautPage />} />
          <Route path="/sante"                 element={<HealthPage />} />
          <Route path="/troubleshooting/:type" element={<TroubleshootingPage />} />
        </Routes>
      </main>
    </BrowserRouter>
  )
}
