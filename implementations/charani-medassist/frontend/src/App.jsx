import React from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'
import ProtectedRoute from './components/common/ProtectedRoute'
import AppLayout from './components/layout/AppLayout'

// Auth
import Login from './pages/auth/Login'
import Register from './pages/auth/Register'

// Dashboard
import Dashboard from './pages/dashboard/Dashboard'
import Profile from './pages/dashboard/Profile'

// Medical
import MedicalHistory from './pages/medical/MedicalHistory'
import AccessManagement from './pages/medical/AccessManagement'
import MyPatients from './pages/medical/MyPatients'

// Symptoms
import SymptomAnalysis from './pages/symptoms/SymptomAnalysis'

// Prediction
import DiseasePrediction from './pages/prediction/DiseasePrediction'

// Risk & Treatment
import RiskAssessment from './pages/risk/RiskAssessment'
import TreatmentRecommendations from './pages/treatment/TreatmentRecommendations'

// Reports
import HealthReports from './pages/reports/HealthReports'

// Analytics
import Analytics from './pages/analytics/Analytics'

// Admin
import UserManagement from './pages/admin/UserManagement'

export default function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <BrowserRouter>
          <Routes>
            {/* Public */}
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/" element={<Navigate to="/dashboard" replace />} />

            {/* Protected — all authenticated */}
            <Route element={<ProtectedRoute><AppLayout /></ProtectedRoute>}>
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/profile" element={<Profile />} />
              <Route path="/medical" element={<MedicalHistory />} />
              <Route path="/access" element={<AccessManagement />} />
              <Route path="/symptoms" element={<SymptomAnalysis />} />
              <Route path="/prediction" element={<DiseasePrediction />} />
              <Route path="/risk" element={<RiskAssessment />} />
              <Route path="/treatment" element={<TreatmentRecommendations />} />
              <Route path="/reports" element={<HealthReports />} />

              {/* Doctor only */}
              <Route path="/patients" element={
                <ProtectedRoute allowedRoles={['doctor', 'admin']}><MyPatients /></ProtectedRoute>
              } />

              {/* Admin only */}
              <Route path="/admin/users" element={
                <ProtectedRoute allowedRoles={['admin']}><UserManagement /></ProtectedRoute>
              } />
              <Route path="/analytics" element={
                <ProtectedRoute allowedRoles={['admin']}><Analytics /></ProtectedRoute>
              } />
            </Route>

            {/* Catch-all */}
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </BrowserRouter>
      </ToastProvider>
    </AuthProvider>
  )
}
