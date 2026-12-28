import api from './client'

// Auth
export const authApi = {
  register: data => api.post('/auth/register', data),
  login:    data => api.post('/auth/login', data),
  me:       ()   => api.get('/auth/me'),
}

// Users / Admin
export const userApi = {
  updateProfile: data     => api.put('/users/me', data),
  listDoctors:   ()       => api.get('/users/doctors'),
  listUsers:     ()       => api.get('/users/'),
  changeRole:    (id, r)  => api.put(`/users/${id}/role`, { role: r }),
  changeStatus:  (id, s)  => api.put(`/users/${id}/status`, { is_active: s }),
  adminStats:    ()       => api.get('/users/admin/stats'),
}

// Medical
export const medicalApi = {
  createRecord:        data           => api.post('/medical/records', data),
  listRecords:         (p=0,l=20)     => api.get(`/medical/records?skip=${p}&limit=${l}`),
  getRecord:           id             => api.get(`/medical/records/${id}`),
  updateRecord:        (id, data)     => api.put(`/medical/records/${id}`, data),
  deleteRecord:        id             => api.delete(`/medical/records/${id}`),
  getPatientRecords:   (pid,p=0,l=20) => api.get(`/medical/patients/${pid}/records?skip=${p}&limit=${l}`),
  grantAccess:         doctorId       => api.post('/medical/access/grant', { doctor_id: doctorId }),
  revokeAccess:        doctorId       => api.delete(`/medical/access/revoke/${doctorId}`),
  listAccess:          ()             => api.get('/medical/access/list'),
  myPatients:          ()             => api.get('/medical/access/my-patients'),
}

// Symptoms
export const symptomApi = {
  list:            search => api.get(`/symptoms/?search=${search || ''}`),
  correlations:    name   => api.get(`/symptoms/correlations/${name}`),
  submitAssessment: data  => api.post('/symptoms/assessments', data),
  listAssessments: ()     => api.get('/symptoms/assessments'),
}

// Predictions
export const predictionApi = {
  predict: symptoms => api.post('/predictions/predict', { symptoms }),
  history: ()       => api.get('/predictions/history'),
}

// Risk
export const riskApi = {
  assess:          data  => api.post('/risk/assess', data),
  listAssessments: ()    => api.get('/risk/assessments'),
  getAssessment:   id    => api.get(`/risk/assessments/${id}`),
  listRecs:        ()    => api.get('/risk/recommendations'),
  getRec:          raId  => api.get(`/risk/recommendations/${raId}`),
}

// Reports
export const reportApi = {
  generate:  ()  => api.post('/reports/generate'),
  list:      ()  => api.get('/reports/'),
  get:       id  => api.get(`/reports/${id}`),
  downloadPdf: id => api.get(`/reports/${id}/download`, { responseType: 'blob' }),
}

// Analytics
export const analyticsApi = {
  summary:          () => api.get('/analytics/summary'),
  diseaseDistrib:   () => api.get('/analytics/disease-distribution'),
  symptomTrends:    () => api.get('/analytics/symptom-trends'),
  riskDistrib:      () => api.get('/analytics/risk-distribution'),
  assessmentStats:  () => api.get('/analytics/assessment-stats'),
}
