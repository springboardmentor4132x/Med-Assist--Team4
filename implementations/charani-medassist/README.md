# MedAssist AI – Healthcare Management Platform

An AI-assisted healthcare management platform that brings patient health records, symptom analysis, disease prediction, risk assessment, treatment recommendations, and health analytics together in one application.

This project demonstrates full-stack application development, REST API integration, relational database management, machine learning integration, authentication, and role-based access control.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Problem Statement](#2-problem-statement)
3. [Project Objectives](#3-project-objectives)
4. [Key Features](#4-key-features)
5. [System Modules and Implementation](#5-system-modules-and-implementation)
6. [Technology Stack](#6-technology-stack)
7. [System Architecture](#7-system-architecture)
8. [Application Workflow](#8-application-workflow)
9. [Database Design](#9-database-design)
10. [Project Structure](#10-project-structure)
11. [Prerequisites](#11-prerequisites)
12. [Installation and Setup](#12-installation-and-setup)
13. [Environment Configuration](#13-environment-configuration)
14. [Running the Application](#14-running-the-application)
15. [API Documentation](#15-api-documentation)
16. [Testing](#16-testing)
17. [Screenshots](#17-screenshots)
18. [Limitations and Future Enhancements](#18-limitations-and-future-enhancements)
19. [Disclaimer](#19-disclaimer)

---

## 1. Project Overview

MedAssist AI is a web-based healthcare management platform designed to help patients manage their health information and access AI-assisted health insights.

The application provides separate access for patients, doctors, and administrators. Patients can manage their medical information, submit symptoms, view prediction and risk assessment results, and access generated health reports. Doctors can access patient information when permission is granted, while administrators can manage users and view platform analytics.

The project integrates:

- React-based frontend for user interaction.
- FastAPI backend for application logic and REST APIs.
- PostgreSQL for persistent data storage.
- Machine learning for symptom-based disease prediction.
- Rule-based logic for health risk assessment.
- JWT authentication and role-based access control.

## 2. Problem Statement

Patient health information is often distributed across different records and systems. Managing medical history, monitoring symptoms, and accessing relevant health information can become difficult.

Healthcare professionals also need an organized way to access patient information while respecting patient permissions.

MedAssist AI aims to address these challenges through a unified platform that supports health record management, symptom assessment, AI-assisted predictions, risk evaluation, and report generation.

## 3. Project Objectives

- Develop a centralized platform for managing patient health information.
- Implement secure user authentication and role-based access.
- Enable patients to record and assess reported symptoms.
- Integrate machine learning for symptom-based disease prediction.
- Implement structured health risk assessment.
- Generate downloadable PDF health reports.
- Provide controlled access to patient records.
- Present administrative analytics using application data.

## 4. Key Features

| Feature | Implementation |
|---|---|
| User Authentication | Registration, login and JWT-based authentication |
| Role-Based Access | Separate patient, doctor and administrator permissions |
| Medical History | Create, view, update and manage patient health records |
| Patient Access Control | Grant and revoke doctor access to patient records |
| Symptom Catalogue | Searchable symptom information and categories |
| Symptom Assessment | Submit and store patient-reported symptoms |
| Disease Prediction | Machine-learning-based symptom prediction |
| Risk Assessment | Rule-based risk scoring and severity classification |
| Treatment Recommendations | General recommendations based on assessment results |
| Health Reports | Generate and download PDF reports |
| Analytics Dashboard | Visualize platform statistics and health-related data |

## 5. System Modules and Implementation

### Module 1 – User Management and Authentication

This module manages user registration, authentication, profiles, and access permissions.

**Implementation:**
- User registration and login through backend REST APIs.
- JWT-based authentication.
- Password hashing.
- Role-based access for patients, doctors, and administrators.
- User status and account management.
- Patient-controlled doctor access permissions.

### Module 2 – Symptom Collection and Analysis

This module allows patients to select and submit symptoms for assessment.

**Implementation:**
- Searchable symptom catalogue.
- Symptom descriptions and categories.
- Symptom assessment submission.
- Storage of patient assessment information.
- Symptom correlation functionality.

### Module 3 – Disease Prediction

This module integrates a machine learning model to predict possible diseases from submitted symptoms.

**Implementation:**
- SVM-based classification.
- Dataset preprocessing and feature preparation.
- Model training and serialization.
- Prediction based on submitted symptom features.
- Prediction results presented as informational health insights.

The prediction output is not a medical diagnosis. Model performance should be evaluated using the actual test-set results from the training process.

### Module 4 – Risk Assessment

This module evaluates reported health information using a rule-based assessment approach.

**Implementation:**
- Evaluation of selected symptoms.
- Consideration of relevant health factors and comorbidities.
- Risk score generation.
- Severity classification.
- Structured explanations and warnings.
- Emergency-related warning logic for specified high-risk combinations.

### Module 5 – Treatment Recommendations

This module provides general recommendations based on assessment results.

**Implementation:**
- Recommendation generation using assessment outcomes.
- General health guidance.
- Lifestyle-related suggestions.
- Warnings and informational messages.

Recommendations are intended for informational purposes and are not prescriptions.

### Module 6 – Health Reports

This module allows health information to be compiled into downloadable reports.

**Implementation:**
- PDF generation using ReportLab.
- Patient information and medical record summaries.
- Risk assessment information.
- Report storage and retrieval.
- PDF download functionality.

### Module 7 – Analytics Dashboard

This module provides administrators with an overview of platform data.

**Implementation:**
- User statistics.
- Disease distribution.
- Symptom frequency information.
- Risk severity distribution.
- Interactive data visualizations using Recharts.

## 6. Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| React | User interface development |
| Vite | Frontend development and build tool |
| React Router | Client-side navigation |
| Bootstrap | Responsive UI styling |
| Recharts | Data visualization |
| Axios | HTTP requests and API integration |

### Backend

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API development |
| SQLAlchemy | Database ORM |
| Pydantic | Request and response validation |
| Python-JOSE | JWT handling |
| Passlib and bcrypt | Password hashing |
| ReportLab | PDF report generation |
| Psycopg2 | PostgreSQL connectivity |

### Machine Learning

| Technology | Purpose |
|---|---|
| Scikit-learn | SVM model implementation |
| Pandas | Dataset processing |
| NumPy | Numerical operations |
| Joblib | Model serialization |

### Database

- PostgreSQL – Application database.
- SQLite – Database used by the test suite.

## 7. System Architecture

MedAssist AI follows a layered full-stack architecture.

```text
                  USER
                    |
                    v
          REACT FRONTEND
       (Pages, Components, UI)
                    |
                    v
            AXIOS API CLIENT
                    |
                    v
            FASTAPI BACKEND
                    |
          +---------+---------+
          |         |         |
          v         v         v
      API ROUTES  SERVICES  SECURITY
          |         |      JWT / RBAC
          +---------+---------+
                    |
          +---------+---------+
          |         |         |
          v         v         v
      POSTGRESQL   ML MODEL  REPORT
      DATABASE     (SVM)     GENERATION
```

**Architecture components:**

- **Frontend:** Handles user interaction, navigation, forms, and visualization.
- **API layer:** Receives HTTP requests and returns structured responses.
- **Service layer:** Implements application operations and business logic.
- **Security layer:** Handles authentication and access control.
- **Database:** Stores user, medical, assessment, prediction, and report information.
- **ML component:** Performs symptom-based disease prediction.
- **Report generation:** Creates downloadable health reports.

## 8. Application Workflow

1. A user registers or logs into the application.
2. The backend authenticates the user and provides an access token.
3. The frontend uses the authenticated session to access permitted features.
4. A patient can manage medical records and submit symptom information.
5. The backend processes the assessment and invokes the relevant prediction and risk assessment functionality.
6. The application presents the available results and general recommendations.
7. Health information can be included in generated PDF reports.
8. Administrators can access authorized analytics and user management features.

## 9. Database Design

The application uses PostgreSQL for persistent storage.

| Table | Purpose |
|---|---|
| `users` | User accounts, roles and account status |
| `medical_records` | Patient medical history |
| `access_permissions` | Patient-to-doctor access permissions |
| `symptoms` | Symptom catalogue |
| `symptom_assessments` | Submitted symptom assessments |
| `disease_predictions` | Prediction results |
| `risk_assessments` | Health risk assessment records |
| `treatment_recommendations` | Generated recommendation records |
| `health_reports` | Generated report information |

SQLAlchemy is used for database interaction, while foreign-key relationships support data integrity.

## 10. Project Structure

```text
medassist_ai/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       └── endpoints/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── context/
│   │   └── pages/
│   ├── package.json
│   └── .env.example
│
├── ml/
│   ├── train.py
│   └── models/
│
├── docker-compose.yml
├── .gitignore
└── README.md
```

## 11. Prerequisites

Install the following before running the application:

- Python 3.11 or higher.
- Node.js and npm.
- PostgreSQL 14 or higher.
- Git.

## 12. Installation and Setup

### Step 1 – Clone the Repository

```bash
git clone <REPOSITORY_URL>
cd medassist_ai
```

### Step 2 – Configure PostgreSQL

Create a database and a dedicated database user.

```sql
CREATE DATABASE medassist_ai;

CREATE USER medassist_user
WITH PASSWORD 'YOUR_DB_PASSWORD';

GRANT ALL PRIVILEGES
ON DATABASE medassist_ai
TO medassist_user;
```

Ensure the database user has the required schema privileges for your PostgreSQL version and setup.

### Step 3 – Set Up the Backend

```bash
cd backend

python -m venv venv
```

**Windows:**

```powershell
.\venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
source venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

Configure the environment:

```powershell
Copy-Item .env.example .env
```

Edit `.env` with your local database credentials and application secrets.

Initialize the database:

```bash
python -m app.db.init_db
```

### Step 4 – Set Up the Machine Learning Model

From the project root, run the training script if the required model artifacts are not already available:

```bash
python ml/train.py
```

Follow the training script's output and verify that the expected model artifacts are generated.

### Step 5 – Set Up the Frontend

Open another terminal:

```bash
cd frontend
npm install
```

Configure the frontend environment:

```powershell
Copy-Item .env.example .env
```

Set the backend API URL in the frontend environment file if necessary.

## 13. Environment Configuration

### Backend – `backend/.env`

```env
DATABASE_URL=postgresql://YOUR_DB_USER:YOUR_DB_PASSWORD@localhost:5432/medassist_ai

SECRET_KEY=REPLACE_WITH_A_RANDOM_SECRET_KEY
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

APP_NAME=MedAssist AI
DEBUG=True

ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000

FIRST_ADMIN_EMAIL=admin@example.com
FIRST_ADMIN_PASSWORD=REPLACE_WITH_A_STRONG_PASSWORD
```

### Frontend – `frontend/.env`

```env
VITE_API_BASE_URL=http://localhost:8000
```

**Security note:** Never commit actual `.env` files, passwords, database credentials, or secret keys to GitHub. Use `.env.example` files containing placeholders.

## 14. Running the Application

Start the backend from the `backend/` directory:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Start the frontend from the `frontend/` directory in another terminal:

```bash
npm run dev
```

Open the frontend:

```text
http://localhost:5173
```

The backend API is available at:

```text
http://localhost:8000
```

## 15. API Documentation

FastAPI provides interactive API documentation.

| Documentation | URL |
|---|---|
| Swagger UI | `http://localhost:8000/docs` |
| ReDoc | `http://localhost:8000/redoc` |

### Important API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/register` | User registration |
| POST | `/api/v1/auth/login` | User login |
| GET | `/api/v1/auth/me` | Current user profile |
| GET | `/api/v1/medical/records` | Retrieve medical records |
| POST | `/api/v1/medical/records` | Create medical record |
| POST | `/api/v1/medical/access/grant` | Grant doctor access |
| GET | `/api/v1/symptoms/` | Retrieve symptoms |
| POST | `/api/v1/symptoms/assessments` | Submit symptom assessment |
| POST | `/api/v1/predictions/predict` | Generate disease prediction |
| POST | `/api/v1/risk/assess` | Perform risk assessment |
| GET | `/api/v1/risk/recommendations` | Retrieve recommendations |
| POST | `/api/v1/reports/generate` | Generate PDF report |
| GET | `/api/v1/analytics/summary` | Retrieve analytics summary |

## 16. Testing

The backend test suite uses pytest.

Run the tests from the backend directory:

```bash
python -m pytest tests/ -v
```

Run tests with coverage:

```bash
python -m pytest tests/ -v --cov=app --cov-report=term-missing
```

Testing areas include:

- User registration and authentication.
- JWT validation.
- Role and permission enforcement.
- Medical record operations.
- Patient-to-doctor access control.
- Symptom assessment.
- Risk assessment.
- Recommendation generation.
- Health report generation.
- Analytics access control.

Add the latest verified test results here before submission.

## 17. Screenshots

Add screenshots of the actual running application to demonstrate the implemented features.

Suggested screenshots:

| Screenshot | What it demonstrates |
|---|---|
| Login and Registration | Authentication interface |
| Patient Dashboard | Patient overview |
| Medical History | Patient record management |
| Symptom Assessment | Symptom submission |
| Disease Prediction | Prediction output |
| Risk Assessment | Risk score and severity |
| Health Reports | PDF report functionality |
| Doctor Dashboard | Authorized patient information |
| Admin Dashboard | Analytics and user management |

Store screenshots in a folder such as `docs/screenshots/` and link them here.

## 18. Limitations and Future Enhancements

### Current Limitations

- Disease prediction is based on the available training dataset and is not a clinically validated diagnostic system.
- Prediction quality depends on dataset quality and model evaluation.
- Risk assessment uses predefined rules and cannot replace professional medical evaluation.
- The application is currently intended as a demonstration and learning project.

### Future Enhancements

- Expand and improve the training dataset.
- Evaluate additional machine learning algorithms.
- Improve model validation and performance monitoring.
- Add more healthcare integrations.
- Enhance accessibility and mobile responsiveness.
- Introduce additional reporting and analytics capabilities.
- Improve automated testing and deployment workflows.

## 19. Disclaimer

MedAssist AI is an educational and demonstration project. Its disease predictions, risk assessments, and recommendations are informational only.

The application has not been validated for clinical use and must not be used to diagnose diseases, prescribe treatments, or make real-world medical decisions. Always consult a qualified healthcare professional.

---

**Project:** MedAssist AI – Healthcare Management Platform

**Repository:** [Add your GitHub repository URL]

**Project Documentation:** This README describes the system architecture, implemented modules, technology stack, setup process, and application functionality.

**Note:** Update the screenshots, repository link, and test results to match the final verified implementation before submission.