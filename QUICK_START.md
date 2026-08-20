# Quick Reference Card

## 🚀 Start Both Services

### Terminal 1: Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate              # Windows
pip install -r requirements.txt
python main.py
```
**Result:** `http://localhost:5000` ✅

### Terminal 2: Frontend
```bash
npm install
npm run dev
```
**Result:** `http://localhost:5173` ✅

---

## 📍 Key URLs

| Purpose | URL |
|---------|-----|
| Frontend App | http://localhost:5173 |
| Backend API | http://localhost:5000 |
| API Docs | http://localhost:5000/docs |
| Health Check | http://localhost:5000/health |

---

## 📊 Main Operations

### 1. Create Patient
```bash
POST /api/patients
{
  "name": "John Doe",
  "age": 55,
  "gender": "Male",
  "medicalConditions": [],
  "currentMedications": [],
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
Returns: `patient_id`

### 2. Make Prediction
```bash
POST /api/predictions/behrt?patient_id={patient_id}
```
Returns: Risk score, level, SHAP values

### 3. Get SHAP Explanation
```bash
GET /api/explanations/{prediction_id}
```
Returns: Feature importance, impacts

### 4. Export Data
```bash
GET /api/records/export?format=csv
```
Downloads: predictions.csv

---

## 🔍 Quick Test

```bash
# Test backend
curl http://localhost:5000/health

# Test API docs
# Open browser to: http://localhost:5000/docs
```

---

## 📁 File Locations

| What | Where |
|------|-------|
| Backend | `backend/` |
| Frontend | `frontend/` (root) |
| Backend Config | `backend/.env` |
| Frontend Config | `.env` |
| Models | `src/utils/*.pth` |
| Setup Guide | `SETUP.md` |
| API Testing | `API_TESTING_GUIDE.md` |

---

## ⚙️ Common Issues & Fixes

| Problem | Solution |
|---------|----------|
| Port 5000 in use | `netstat -ano \| findstr :5000` then `taskkill /PID <PID> /F` |
| Models not loading | Place `.pth` files in `src/utils/` |
| CORS error | Check `VITE_API_URL=http://localhost:5000/api` in `.env` |
| Connection refused | Start backend first: `python main.py` |

---

## 📝 Environment Files

### Backend (backend/.env)
```
DATABASE_URL=sqlite:///./cvd_predictions.db
FRONTEND_URL=http://localhost:5173
```

### Frontend (.env)
```
VITE_API_URL=http://localhost:5000/api
```

---

## 🧪 Test Flow

1. ✅ Create patient (get ID)
2. ✅ Predict with BEHRT (get prediction ID)
3. ✅ View SHAP explanation
4. ✅ Try RNN and Logistic models
5. ✅ Export data as CSV

---

## 📚 Documentation

- **Complete Setup** → `SETUP.md`
- **Backend Details** → `backend/README.md`
- **API Examples** → `API_TESTING_GUIDE.md`
- **Interactive Docs** → `http://localhost:5000/docs`

---

## 🔗 Connection Flow

```
Frontend (React)
   ↓
axios api.ts
   ↓
http://localhost:5000/api/...
   ↓
Backend (FastAPI)
   ↓
ML Model / Database
   ↓
JSON Response
   ↓
Frontend displays result
```

---

## 📦 Installed Components

✅ FastAPI backend  
✅ SQLAlchemy ORM  
✅ PyTorch models  
✅ SHAP explanations  
✅ CSV/JSON export  
✅ CORS middleware  
✅ Error handling  

---

## 🎯 Next: Production

1. Place real model files
2. Switch to PostgreSQL
3. Deploy backend (Gunicorn)
4. Deploy frontend (Vercel)
5. Set up monitoring

---

**Ready to predict CVD risk!** 🏥

See `SETUP.md` for detailed instructions.
