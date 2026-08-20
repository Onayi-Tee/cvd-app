# CVD Risk Prediction System - Setup Guide

Complete guide to set up and run both frontend and backend.

## System Architecture

```
Frontend (React + Vite)          Backend (FastAPI)
├── src/                         ├── main.py
├── App.tsx                      ├── config.py
└── components/                  ├── models.py
                                 ├── routes/
                                 └── ml_service.py
                                 
Connected via: http://localhost:5000/api
```

## Prerequisites

- **Node.js** 18+ (for frontend)
- **Python** 3.8+ (for backend)
- **pip** (Python package manager)
- **Git** (optional)

---

## Installation & Setup

### Step 1: Set Up Backend

#### 1.1 Open Terminal/PowerShell and Navigate to Backend

```bash
cd "your-project-path/cc/backend"
```

#### 1.2 Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

#### 1.3 Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- FastAPI - Web framework
- Uvicorn - ASGI server
- SQLAlchemy - Database ORM
- PyTorch - ML framework
- scikit-learn - ML utilities
- And other dependencies

#### 1.4 Verify Environment File

The `.env` file should already exist with correct settings:
```
DATABASE_URL=sqlite:///./cvd_predictions.db
API_PORT=5000
FRONTEND_URL=http://localhost:5173
```

#### 1.5 Start Backend Server

**Option A: Using Python directly**
```bash
python main.py
```

**Option B: Using provided script**

Windows:
```bash
run.bat
```

macOS/Linux:
```bash
bash run.sh
```

**Success indicators:**
```
INFO:     Application startup complete
INFO:     Uvicorn running on http://0.0.0.0:5000
```

#### 1.6 Verify Backend is Running

Open browser and go to:
- API Docs: `http://localhost:5000/docs`
- Health Check: `http://localhost:5000/health`

You should see the Swagger UI and health status.

---

### Step 2: Set Up Frontend

#### 2.1 Open New Terminal and Navigate to Frontend

```bash
cd "your-project-path/cc"
```

#### 2.2 Install Dependencies

```bash
npm install
```

#### 2.3 Verify Environment File

The `.env` file is already configured:
```
VITE_API_URL=http://localhost:5000/api
VITE_APP_ENV=development
```

#### 2.4 Start Frontend Development Server

```bash
npm run dev
```

**Success indicators:**
```
  VITE v4.x.x  build xxx for development
  ➜  Local:   http://localhost:5173/
  ➜  Press q to quit
```

---

## Running Both Services

### Terminal Setup

**Keep these terminals running:**

1. **Terminal 1: Backend**
   ```bash
   cd backend
   venv\Scripts\activate  # or source venv/bin/activate on Mac/Linux
   python main.py        # or run.bat / bash run.sh
   ```

2. **Terminal 2: Frontend**
   ```bash
   npm run dev
   ```

### Access the Application

Open browser and go to:
- **Frontend**: `http://localhost:5173`
- **Backend API**: `http://localhost:5000/api`
- **API Documentation**: `http://localhost:5000/docs`

---

## Model Files

Your ML models should be located at:
```
src/utils/
├── behrt_model.pth       ← BEHRT model weights
├── behrt_optimizer.pth   ← BEHRT optimizer
├── rnn_model.pth         ← RNN model weights
├── lstm_model.pth        ← LSTM model weights
├── scaler.pkl            ← Feature scaler (optional)
└── vocabulary.pkl        ← Vocabulary (optional)
```

**Note:** If model files are missing:
- Backend will show warnings but still run
- Backend will use mock predictions for testing
- Place actual model files to use real predictions

---

## API Workflow

### 1. Create Patient
```bash
POST http://localhost:5000/api/patients
Content-Type: application/json

{
  "name": "John Doe",
  "age": 55,
  "gender": "Male",
  "medicalConditions": ["Hypertension"],
  "currentMedications": ["Lisinopril"],
  "labResults": {
    "totalCholesterol": 240,
    "bloodPressure": "140/90",
    "fastingGlucose": 130,
    "triglycerides": 200,
    "ldlCholesterol": 160,
    "hdlCholesterol": 35,
    "hemoglobinA1c": 7.5
  }
}
```

Response:
```json
{
  "id": "P1A2B3C4D5E6F",
  "name": "John Doe",
  ...
  "createdAt": "2024-01-15T10:30:00"
}
```

### 2. Get Prediction
```bash
POST http://localhost:5000/api/predictions/behrt?patient_id=P1A2B3C4D5E6F
```

Response:
```json
{
  "id": "PRED1234567890",
  "patientId": "P1A2B3C4D5E6F",
  "riskScore": 0.75,
  "riskLevel": "High",
  "probability": 0.75,
  "confidence": 0.92,
  "model": "BEHRT",
  "timestamp": "2024-01-15T10:31:00",
  "shapValues": [...],
  "explanation": "Patient has high CVD risk..."
}
```

### 3. View SHAP Explanation
```bash
GET http://localhost:5000/api/explanations/PRED1234567890
```

### 4. Export Predictions
```bash
GET http://localhost:5000/api/records/export?format=csv
```

---

## Troubleshooting

### Backend Won't Start

**Error: "Port 5000 already in use"**
```bash
# Windows - Find process on port 5000
netstat -ano | findstr :5000
taskkill /PID <PID> /F

# Mac/Linux
lsof -i :5000
kill -9 <PID>
```

**Error: "ModuleNotFoundError"**
```bash
# Ensure virtual environment is activated
which python    # Mac/Linux
where python    # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

**Error: "Database locked"**
```bash
# Delete database and restart
rm cvd_predictions.db
python main.py
```

### Frontend Won't Connect to Backend

**Error: "Failed to fetch" or CORS errors**

1. Check backend is running: `http://localhost:5000/health`
2. Verify `.env` has correct API URL:
   ```
   VITE_API_URL=http://localhost:5000/api
   ```
3. Restart frontend after changing .env:
   ```bash
   npm run dev
   ```

**Error: "Network error"**
- Check firewall settings
- Ensure both services are on same network
- Try restarting both services

### Model Files Missing

**Warnings in backend console:**
```
WARNING: No model files found. Make sure .pth files are in the correct location
```

**Solution:**
1. Place `.pth` and `.pkl` files in `src/utils/` directory
2. Restart backend
3. Backend will load real models and use real predictions

---

## Development Workflow

### Making Changes

**Frontend Changes:**
- Edit files in `src/` 
- Hot reload happens automatically
- No restart needed

**Backend Changes:**
- Edit files in `backend/`
- Restart backend server
- Use `--reload` flag for auto-reload:
  ```bash
  uvicorn main:app --reload --host 0.0.0.0 --port 5000
  ```

### Testing with cURL

**Create a patient:**
```bash
curl -X POST "http://localhost:5000/api/patients" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Patient",
    "age": 50,
    "gender": "Male",
    "medicalConditions": [],
    "currentMedications": [],
    "labResults": {
      "totalCholesterol": 200,
      "bloodPressure": "120/80",
      "fastingGlucose": 100,
      "triglycerides": 150,
      "ldlCholesterol": 130,
      "hdlCholesterol": 50,
      "hemoglobinA1c": 5.5
    }
  }'
```

**Get all patients:**
```bash
curl "http://localhost:5000/api/patients"
```

**Make a prediction (replace PATIENT_ID):**
```bash
curl -X POST "http://localhost:5000/api/predictions/behrt?patient_id=PATIENT_ID"
```

---

## Production Deployment

### Backend Deployment

**Option 1: Using Gunicorn**
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 main:app
```

**Option 2: Using Docker**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "5000"]
```

### Frontend Deployment

**Build for production:**
```bash
npm run build
```

This creates `dist/` folder ready for deployment.

---

## Monitoring & Logs

### Backend Logs

The backend server logs all requests and errors. Check for:
- Failed API calls
- Model inference issues
- Database errors

### View Request Logs

In the backend terminal, you'll see:
```
INFO:     127.0.0.1:12345 - "POST /api/patients HTTP/1.1" 200
INFO:     127.0.0.1:12345 - "POST /api/predictions/behrt HTTP/1.1" 200
```

### Enable Debug Logging

Edit `backend/main.py` and set:
```python
logging.basicConfig(level=logging.DEBUG)
```

---

## Next Steps

1. ✅ Both services running
2. ✅ Frontend connected to backend
3. 📝 Add actual model files
4. 🔐 Configure authentication (Firebase)
5. 📊 Test all prediction models
6. 🚀 Deploy to production

---

## Quick Reference

| Component | URL | Status |
|-----------|-----|--------|
| Frontend  | http://localhost:5173 | ✓ React/Vite |
| Backend   | http://localhost:5000 | ✓ FastAPI |
| API Docs  | http://localhost:5000/docs | ✓ Swagger UI |
| Health    | http://localhost:5000/health | ✓ Status Check |

---

## Support & Resources

- **FastAPI Docs**: https://fastapi.tiangolo.com
- **React Docs**: https://react.dev
- **Vite Docs**: https://vitejs.dev
- **SQLAlchemy Docs**: https://docs.sqlalchemy.org

---

## Environment Variables Reference

### Backend (.env)
```
DATABASE_URL              # Database connection string
API_PORT                  # API server port (default: 5000)
FRONTEND_URL              # Frontend address for CORS
SCALER_PATH               # Path to feature scaler
VOCAB_PATH                # Path to vocabulary
JWT_SECRET_KEY            # JWT signing key
ENVIRONMENT               # development or production
```

### Frontend (.env)
```
VITE_API_URL              # Backend API URL
VITE_APP_ENV              # App environment
```

---

**Setup Complete!** 🎉

Your CVD Risk Prediction system is now running. Start creating patients and making predictions!
