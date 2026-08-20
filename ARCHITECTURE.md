# System Architecture Overview

## Complete System Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    CVD RISK PREDICTION SYSTEM                   │
└─────────────────────────────────────────────────────────────────┘

┌──────────────────────────────┐    HTTP/JSON    ┌──────────────────────────────┐
│                              │ <━━━━━━━━━━━━━> │                              │
│    FRONTEND (React)          │                  │    BACKEND (FastAPI)         │
│                              │ port 5173        │                              │
├──────────────────────────────┤                  │ port 5000                    │
│                              │                  │                              │
│ ┌─ Components ───────────┐   │                  │ ┌─ API Routes ────────────┐  │
│ │ - LoginSignupPage      │   │                  │ │ - patients.py (CRUD)    │  │
│ │ - PatientInputForm     │   │                  │ │ - predictions.py (3 ML) │  │
│ │ - PredictionResults    │   │                  │ │ - metrics.py (compare)  │  │
│ │ - SHAPVisualization    │   │                  │ │ - explanations.py (SHAP)│  │
│ │ - ResourcesSection     │   │                  │ │ - records.py (export)   │  │
│ └────────────────────────┘   │                  │ └─────────────────────────┘  │
│                              │                  │                              │
│ ┌─ Services ──────────────┐  │                  │ ┌─ Services ──────────────┐  │
│ │ - api.ts (AXIOS)        │  │ ◀─ Endpoint ─▶   │ │ - ml_service.py         │  │
│ │ - types.ts (TS types)   │  │   Calls          │ │ - database.py           │  │
│ │ - mockData.ts           │  │                  │ │ - config.py             │  │
│ └────────────────────────┘   │                  │ └─────────────────────────┘  │
│                              │                  │                              │
│ ┌─ State Management ──────┐  │                  │ ┌─ Models ────────────────┐  │
│ │ - AuthContext.tsx       │  │                  │ │ - models.py (SQLAlchemy)│  │
│ │ - Custom Hooks          │  │                  │ │ - schemas.py (Pydantic) │  │
│ └────────────────────────┘   │                  │ └─────────────────────────┘  │
│                              │                  │                              │
└──────────────────────────────┘                  └──────────────────────────────┘
         ▲                                                    ▲
         │                                                    │
         └─────────────────┬──────────────────────────────────┘
                           │
                           ▼
                     DATABASE LAYER
                    
        ┌────────────────────────────────────────┐
        │    SQLAlchemy ORM (SQLite/PostgreSQL)  │
        ├────────────────────────────────────────┤
        │                                        │
        │  Tables:                               │
        │  • patients          - Patient data    │
        │  • predictions       - ML predictions  │
        │  • records           - Saved records   │
        │  • model_metrics     - Performance     │
        │                                        │
        └────────────────────────────────────────┘
                           ▲
                           │
                           ▼
                    ML SERVICE LAYER
        
        ┌────────────────────────────────────────┐
        │     Machine Learning Service           │
        ├────────────────────────────────────────┤
        │                                        │
        │  Models:                               │
        │  • BEHRT        (behrt_model.pth)      │
        │  • RNN          (rnn_model.pth)        │
        │  • LSTM         (lstm_model.pth)       │
        │                                        │
        │  Preprocessing:                        │
        │  • Scaler       (scaler.pkl)           │
        │  • Vocabulary   (vocabulary.pkl)       │
        │                                        │
        │  Features:                             │
        │  • SHAP Explanations                   │
        │  • Feature Importance                  │
        │  • Risk Scoring                        │
        │                                        │
        └────────────────────────────────────────┘
```

---

## Request-Response Flow

```
USER INTERACTION
      │
      ▼
┌─────────────────────────┐
│  Frontend Component     │
│  (e.g., Patient Form)   │
└───────────┬─────────────┘
            │
            ▼ onClick/onSubmit
┌─────────────────────────┐
│  api.ts (axios)         │
│  POST /api/patients     │
└───────────┬─────────────┘
            │
            ▼ HTTP Request
        ┌───────────────────────────────────────────────┐
        │          INTERNET / LOCALHOST                  │
        │    http://localhost:5000/api/patients         │
        └───────────┬───────────────────────────────────┘
                    │
                    ▼ HTTP Route
        ┌─────────────────────────────────┐
        │  routes/patients.py             │
        │  @router.post("")               │
        │  def create_patient(...)        │
        └───────────┬─────────────────────┘
                    │
                    ▼ Validation
        ┌─────────────────────────────────┐
        │  Pydantic Schema Validation      │
        │  (schemas.py)                   │
        └───────────┬─────────────────────┘
                    │
                    ▼ Processing
        ┌─────────────────────────────────┐
        │  Business Logic                 │
        │  - Generate ID                  │
        │  - Create timestamps            │
        └───────────┬─────────────────────┘
                    │
                    ▼ Database
        ┌─────────────────────────────────┐
        │  SQLAlchemy ORM                 │
        │  db.add() / db.commit()         │
        └───────────┬─────────────────────┘
                    │
                    ▼ Persist
        ┌─────────────────────────────────┐
        │  SQLite Database File           │
        │  cvd_predictions.db             │
        └───────────┬─────────────────────┘
                    │
                    ▼ Return
        ┌─────────────────────────────────┐
        │  JSON Response                  │
        │  {                              │
        │    "id": "P123...",             │
        │    "name": "John Doe",          │
        │    ...                          │
        │  }                              │
        └───────────┬─────────────────────┘
                    │
                    ▼ HTTP Response
        ┌───────────────────────────────{\
        │        INTERNET                 │
        └───────────┬─────────────────────┘
                    │
                    ▼ jsx/tsx
        ┌─────────────────────┐
        │  .then() handler    │
        │  Update state       │
        │  Rerender component │
        └───────────┬─────────┘
                    │
                    ▼
        DISPLAYED ON SCREEN
```

---

## Prediction Flow

```
PREDICTION PROCESS
        │
        ▼
┌──────────────────────────┐
│  Select Patient          │
│  Click "Run Prediction"  │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────────────┐
│  POST /api/predictions/behrt     │
│  ?patient_id=P123...             │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│  routes/predictions.py           │
│  def predict_behrt(...)          │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│  Load Patient Data from DB       │
│  • Demographics                  │
│  • Lab Results                   │
│  • Medical History               │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│  ml_service.predict_behrt()      │
│  • Preprocess data               │
│  • Load model                    │
│  • Run inference                 │
└────────────┬─────────────────────┘
             │
      ┌──────┴──────┐
      │             │
      ▼             ▼
  ┌────────┐   ┌─────────┐
  │ Model  │   │ Scaler  │
  │.pth    │   │.pkl     │
  └────┬───┘   └────┬────┘
       │            │
       └─────┬──────┘
             │
             ▼
┌──────────────────────────────────┐
│  Generate SHAP Values            │
│  • Feature importance            │
│  • Impact scores                 │
│  • Direction (positive/negative) │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│  Calculate Risk Metrics          │
│  • Risk score (0-1)              │
│  • Risk level classification     │
│  • Confidence score              │
│  • Probability                   │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│  Save to Database                │
│  • Store prediction              │
│  • Store SHAP values             │
│  • Create timestamp              │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│  Return JSON Response            │
│  {                               │
│    "id": "PRED...",             │
│    "riskScore": 0.75,            │
│    "riskLevel": "High",          │
│    "shapValues": [...],          │
│    "explanation": "..."          │
│  }                               │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│  Frontend receives response      │
│  • Parse JSON                    │
│  • Update Redux/Context          │
│  • Display results               │
│  • Show SHAP visualization       │
└──────────────────────────────────┘
```

---

## Technology Stack

```
┌─────────────────────────────────────────────────────────┐
│                    FRONTEND LAYER                       │
├─────────────────────────────────────────────────────────┤
│ React 18       - UI Framework                           │
│ TypeScript     - Type Safety                            │
│ Vite           - Build Tool                             │
│ Tailwind CSS   - Styling                                │
│ Axios          - HTTP Client                            │
│ Firebase       - Authentication                         │
│ Chart.js       - SHAP Visualization                     │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                    API LAYER                            │
├─────────────────────────────────────────────────────────┤
│ FastAPI        - Web Framework                          │
│ Uvicorn        - ASGI Server                            │
│ Pydantic       - Data Validation                        │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                    DATA LAYER                           │
├─────────────────────────────────────────────────────────┤
│ SQLAlchemy     - ORM                                    │
│ SQLite/PostgreSQL - Database                           │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                    ML LAYER                             │
├─────────────────────────────────────────────────────────┤
│ PyTorch        - Deep Learning                          │
│ scikit-learn   - ML Utilities                           │
│ SHAP           - Model Interpretability                 │
│ NumPy/Pandas   - Data Processing                        │
└─────────────────────────────────────────────────────────┘
```

---

## Data Models

```
┌─────────────────────────────────────────────────────────┐
│                    PATIENT                              │
├─────────────────────────────────────────────────────────┤
│ id: str                                                 │
│ name: str                                               │
│ age: int                                                │
│ gender: enum (Male/Female/Other)                        │
│ medicalConditions: list[str]                            │
│ currentMedications: list[str]                           │
│ labResults: object                                      │
│   ├─ totalCholesterol: float                            │
│   ├─ bloodPressure: str                                 │
│   ├─ fastingGlucose: float                              │
│   ├─ triglycerides: float                               │
│   ├─ ldlCholesterol: float                              │
│   ├─ hdlCholesterol: float                              │
│   └─ hemoglobinA1c: float                               │
│ createdAt: datetime                                     │
│ updatedAt: datetime                                     │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                    PREDICTION                           │
├─────────────────────────────────────────────────────────┤
│ id: str                                                 │
│ patientId: str (FK → Patient)                           │
│ riskScore: float (0-1)                                  │
│ riskLevel: enum (Low/Medium/High/Critical)              │
│ probability: float                                      │
│ confidence: float                                       │
│ model: enum (BEHRT/RNN/LogisticRegression)             │
│ timestamp: datetime                                     │
│ shapValues: array[object]                               │
│   ├─ feature: str                                       │
│   ├─ value: float                                       │
│   ├─ impact: float                                      │
│   └─ direction: enum (positive/negative/neutral)        │
│ explanation: str                                        │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                    PREDICTION RECORD                    │
├─────────────────────────────────────────────────────────┤
│ id: str                                                 │
│ patientId: str (FK → Patient)                           │
│ patientName: str                                        │
│ predictionId: str (FK → Prediction)                     │
│ timestamp: datetime                                     │
│ notes: str (optional)                                   │
│ createdAt: datetime                                     │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                    MODEL METRICS                        │
├─────────────────────────────────────────────────────────┤
│ id: str                                                 │
│ modelName: str (BEHRT/RNN/LogisticRegression)          │
│ accuracy: float                                         │
│ auc: float (Area Under Curve)                           │
│ precision: float                                        │
│ recall: float                                           │
│ f1Score: float                                          │
│ lastUpdated: datetime                                   │
└─────────────────────────────────────────────────────────┘
```

---

## API Endpoints Map

```
Patients (/api/patients)
├── POST /          → Create patient
├── GET /           → List patients
├── GET /{id}       → Get patient
└── PUT /{id}       → Update patient

Predictions (/api/predictions)
├── POST /behrt?patient_id=X       → BEHRT prediction
├── POST /rnn?patient_id=X         → RNN prediction
├── POST /logistic?patient_id=X    → Logistic prediction
├── GET /{patient_id}/history      → Prediction history
└── GET /                           → All predictions

Metrics (/api/metrics)
├── GET /all        → All model metrics
├── GET /comparison → Model comparison
└── GET /{name}     → Specific model

Explanations (/api/explanations)
├── GET /{pred_id}          → Full explanation
├── GET /{pred_id}/chart    → Chart data
└── GET /{pred_id}/summary  → Summary

Records (/api/records)
├── POST /predictions       → Save record
├── GET /predictions        → Get records
└── GET /export?format=csv/json → Export

System
├── GET /health     → Health check
├── GET /           → API info
└── GET /docs       → Swagger UI
```

---

## Deployment Architecture

```
┌───────────────────────────────────────────────────────┐
│               PRODUCTION DEPLOYMENT                    │
├───────────────────────────────────────────────────────┤
│                                                       │
│  Frontend (Vercel)           Backend (AWS/GCP/Azure) │
│  ├─ Next.js/React            ├─ Gunicorn/Docker     │
│  ├─ CDN                       ├─ PostgreSQL          │
│  ├─ HTTPS Auto               ├─ Redis (optional)    │
│  └─ Auto-deploy              └─ Load Balancer       │
│          ↓                            ↓              │
│  User Browser ←──→ API ←──→ Database                │
│                                                       │
└───────────────────────────────────────────────────────┘
```

---

## Security Layer

```
┌──────────────────────────────────────────────────────┐
│                 SECURITY FEATURES                    │
├──────────────────────────────────────────────────────┤
│                                                      │
│ Frontend                                             │
│ ├─ HTTPS/SSL                                         │
│ ├─ Environment variables                             │
│ └─ Input validation                                  │
│                                                      │
│ Backend                                              │
│ ├─ CORS whitelist                                    │
│ ├─ Pydantic validation                               │
│ ├─ Exception handling                                │
│ ├─ JWT authentication (ready)                        │
│ ├─ Rate limiting (ready)                             │
│ └─ Logging & monitoring                              │
│                                                      │
│ Database                                             │
│ ├─ SQL injection prevention (ORM)                    │
│ ├─ Connection pooling                                │
│ ├─ Transaction management                            │
│ └─ Backup procedures                                 │
│                                                      │
└──────────────────────────────────────────────────────┘
```

---

## Performance Considerations

```
┌────────────────────────────────────────────────────┐
│         OPTIMIZATION OPPORTUNITIES                 │
├────────────────────────────────────────────────────┤
│ • Caching layer for predictions                    │
│ • Database indexing on frequent queries            │
│ • Model serving optimization (ONNX)                │
│ • Async background jobs                           │
│ • CDN for static assets                            │
│ • Gzip compression                                 │
│ • Connection pooling                               │
│ • Redis for session management                     │
└────────────────────────────────────────────────────┘
```

---

**Complete system architecture designed and implemented!** ✅
