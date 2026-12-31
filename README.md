# MedAssist AI — Medical Symptom Analysis & Disease Prediction Platform

**MedAssist AI** is an end-to-end preliminary healthcare decision-support web application built with **FastAPI**, **PostgreSQL**, **scikit-learn (SVM)**, and **React (Vite + Chart.js)**. It covers all **7 modules** from user management and symptom collection through disease prediction, risk assessment, treatment recommendations, PDF health reports, and an interactive analytics dashboard.

> [!WARNING]
> **Medical Disclaimer:** MedAssist AI is an educational prototype and preliminary decision-support tool. Its predictions, risk scores, recommendations, and analytics do **not** constitute medical advice, confirmed diagnoses, or population-level epidemiological data. Users experiencing emergency symptoms should seek immediate professional medical care.

---

## Architecture & Module Overview

```mermaid
flowchart LR
    M1["Module 1: User Mgmt & RBAC"] --> M2["Module 2: Symptom Analysis"]
    M2 --> M3["Module 3: SVM Disease Prediction"]
    M3 --> M4["Module 4: Risk Assessment"]
    M4 --> M5["Module 5: Treatment Recommendations"]
    M5 --> M6["Module 6: Health Reports & PDF"]
    M1 & M2 & M3 & M4 & M6 --> M7["Module 7: Analytics Dashboard"]
```

| Module | Name | Key Capabilities | Backend Location | Frontend Page |
|---|---|---|---|---|
| **1** | **User Management & RBAC** | JWT auth, bcrypt hashing, token revocation on logout, patient profiles, medical history CRUD, patient-to-doctor/clinic sharing grants, admin user management | `backend/app/routers/` (`auth.py`, `users.py`, `history.py`, `access.py`, `admin.py`) | `Login.jsx`, `Register.jsx`, `Profile.jsx`, `MedicalHistory.jsx`, `Sharing.jsx`, `Patients.jsx`, `PatientDetail.jsx`, `AdminUsers.jsx` |
| **2** | **Symptom Analysis** | Searchable catalog of 30 symptoms, duplicate removal, validated symptom assessment persistence | `backend/app/routers/symptoms.py`, `symptom_catalog.py` | `SymptomAnalysis.jsx` (`/symptoms`) |
| **3** | **Disease Prediction (ML)** | `LinearSVC (C=0.1)` trained on `DiseaseAndSymptoms.csv` (41 diseases), multi-hot encoding, top-3 ranked predictions with decision-function scores | `ml/svm/`, `backend/risk_assessment/svm_provider.py`, `router.py` (`prediction_router`) | `DiseasePrediction.jsx` (`/disease-prediction`) |
| **4** | **Risk Assessment** | Independent emergency symptom rules, severity evaluation (`MILD`/`MODERATE`/`SEVERE`), 0–100 risk score with factor breakdown, risk categories (`LOW`–`CRITICAL`) | `backend/risk_assessment/` (`emergency.py`, `severity.py`, `scoring.py`, `engine.py`, `service.py`) | `RiskAssessment.jsx` (`/risk-assessment`) |
| **5** | **Treatment Recommendation** | Seeded knowledge base generating preliminary care, preventive, lifestyle, and follow-up guidance from completed risk assessments | `backend/treatment_recommendation/` (`knowledge_base.py`, `engine.py`, `service.py`, `router.py`) | `TreatmentRecommendation.jsx` (`/recommendations`) |
| **6** | **Health Reports** | Immutable report snapshots combining Modules 1–5 and downloadable PDF generation via ReportLab | `backend/health_reports/` (`pdf_generator.py`, `service.py`, `router.py`) | `HealthReports.jsx` (`/health-reports`) |
| **7** | **Analytics Dashboard** | Role-scoped summary KPIs, disease distribution, symptom trends & co-occurrences, healthcare insights, API latency/error monitoring middleware, Chart.js visualizations | `backend/analytics/` (`middleware.py`, `models.py`, `service.py`, `router.py`) | `AnalyticsDashboard.jsx` (`/analytics`) |

---

## Tech Stack

- **Backend:** Python 3.10+, FastAPI, Uvicorn, SQLAlchemy 2.0, Pydantic v2, PyJWT, bcrypt, ReportLab
- **Machine Learning & Data:** scikit-learn (`1.9.1`), joblib, NumPy, Pandas
- **Database:** PostgreSQL 14+ (or PostgreSQL 16 via Docker)
- **Frontend:** React 18, Vite 5, React Router v6, Axios, Chart.js (`chart.js` + `react-chartjs-2`)

---

## Project Structure

```text
medassist-ai/
├── backend/
│   ├── app/                       # Core FastAPI app, DB, auth, RBAC, Module 1 & 2 routers
│   ├── risk_assessment/           # Module 3 prediction endpoint + Module 4 risk engine
│   ├── treatment_recommendation/  # Module 5 seeded KB & recommendation engine
│   ├── health_reports/            # Module 6 snapshot service & ReportLab PDF generator
│   ├── analytics/                 # Module 7 performance middleware & analytics APIs
│   ├── tests/                     # Unit & integration tests (Modules 3–6)
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/            # Navbar, ProtectedRoute
│   │   ├── pages/                 # All page views across Modules 1–7
│   │   ├── api.js                 # Axios instance & JWT interceptor
│   │   ├── App.jsx                # Role-protected routes
│   │   └── AuthContext.jsx
│   ├── .env.example
│   └── package.json
├── ml/
│   └── svm/                       # Dataset exploration, preprocessing, training, evaluation & saved model
├── datasets/                      # Dataset setup instructions (DiseaseAndSymptoms.csv)
├── docs/                          # Database schema documentation
└── docker-compose.yml             # PostgreSQL 16 container setup
```

---

## Getting Started (Local Setup)

### 1. Prerequisites
| Tool | Version | Check |
|---|---|---|
| Python | 3.10 – 3.14 | `python --version` |
| Node.js (with npm) | 18+ LTS | `node --version` |
| PostgreSQL (or Docker) | 14+ | `psql --version` or `docker --version` |

### 2. Database Setup (choose one)
- **Option A — Docker (run inside `medassist-ai/`):**
  ```bash
  docker compose up -d
  ```
  Starts PostgreSQL 16 on `localhost:5432` with database `medassist` (`postgres` / `postgres`).
- **Option B — Local PostgreSQL:**
  Create a database named `medassist`:
  ```sql
  CREATE DATABASE medassist;
  ```

### 3. Backend Setup
```bash
cd medassist-ai/backend
python -m venv venv

# Activate virtual environment:
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# macOS / Linux:
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env
```
Edit `medassist-ai/backend/.env` and set `DATABASE_URL` (e.g. `postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/medassist`) and a strong `SECRET_KEY`.

Start the FastAPI server:
```bash
uvicorn app.main:app --reload --port 8000
```
- **API & Swagger Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/api/health
- On first startup, database tables, Module 5 recommendation rules, and the default admin account (`admin@medassist.com` / `Admin@12345`) are created automatically.

### 4. Frontend Setup (new terminal)
```bash
cd medassist-ai/frontend
cp .env.example .env          # Windows: copy .env.example .env
npm install
npm run dev
```
- **App URL:** http://localhost:5173

---

## API Endpoints Summary

| Module | Base Prefix | Endpoints |
|---|---|---|
| **Auth** | `/api/auth` | `POST /register`, `POST /login`, `POST /token`, `POST /logout`, `GET /me` |
| **Users & History** | `/api/users`, `/api/history` | Profile read/update; medical record CRUD |
| **Access & Admin** | `/api/access`, `/api/admin` | Grant/revoke doctor/clinic access; admin user, role & status management |
| **Symptoms (Mod 2)** | `/api/symptoms` | `GET ""`, `POST /assessments`, `GET /assessments` |
| **Disease Prediction (Mod 3)** | `/api/v1/disease-predictions` | `POST ""` (top-3 SVM predictions for a saved symptom assessment) |
| **Risk Assessment (Mod 4)** | `/api/v1/risk-assessments` | `POST ""`, `GET /me`, `GET /{assessment_id}`, `GET /{assessment_id}/explanation` |
| **Recommendations (Mod 5)** | `/api/recommendations` | `POST /generate`, `GET /history`, `GET /{assessment_id}` |
| **Health Reports (Mod 6)** | `/api/health-reports` | `POST /generate`, `GET ""`, `GET /summary`, `GET /{report_id}`, `GET /{report_id}/download` (PDF) |
| **Analytics (Mod 7)** | `/api/analytics` | `GET /summary`, `GET /disease-distribution`, `GET /symptom-trends`, `GET /healthcare-insights`, `GET /system-performance` *(admin only)* |

---

## Role-Based Access Control (RBAC)

- **Patient:** Manage profile & medical history, share records with doctors/clinics, submit symptoms, run disease prediction, risk assessment, treatment recommendations, download PDF health reports, and view personal analytics.
- **Doctor / Clinic:** View authorized patients' profiles and medical histories, and view aggregated de-identified analytics scoped to authorized patients.
- **Admin:** Manage users/roles/active status, view global de-identified analytics, and monitor API response times & error rates.

---

## Running Tests

### Backend Unit & Integration Tests
```bash
cd medassist-ai/backend
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```
Includes test suites for Module 3–4 integration (`test_module3_module4_integration.py`), Module 5 recommendations (`test_module5_recommendations.py`), and Module 6 health reports (`test_module6_health_reports.py`).

### Frontend Production Build Check
```bash
cd medassist-ai/frontend
npm run build
```

---

## Additional Documentation
- [Database Schema](medassist-ai/docs/DATABASE_SCHEMA.md)
- [SVM Pipeline & Evaluation](medassist-ai/ml/svm/README.md)
- [Datasets Guide](medassist-ai/datasets/README.md)
