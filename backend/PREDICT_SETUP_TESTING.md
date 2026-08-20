# B-EHRT Prediction with Database Integration - Setup & Testing

## Quick Setup

### 1. Install Backend Dependencies

```bash
cd backend
pip install -r db_requirements.txt
```

### 2. Configure Database

Create `.env` file in backend directory:
```
DATABASE_URL=mysql+mysqlconnector://root:password@localhost:3306/cdss_clinic
API_PORT=5000
```

### 3. Initialize Database

```bash
python -c "from db_models import init_db; init_db()"
```

### 4. Start Backend

```bash
python main.py
```

You should see:
```
INFO: Uvicorn running on http://0.0.0.0:5000
INFO: Loading BEHRT model...
```

### 5. Verify Health Check

```bash
curl http://localhost:5000/api/predict/health
```

Response:
```json
{
  "status": "healthy",
  "service": "B-EHRT Prediction with Database Integration",
  "version": "1.0.0"
}
```

---

## Create Test Data

Before running predictions, create a clinician and patient in the database.

### Python Script

```python
from datetime import date
from db_integration import get_database_manager

db = get_database_manager()

# Register clinician
result = db.register_clinician(
    username='dr_test',
    password='TestPass123!',
    role='doctor',
    email='dr.test@clinic.com',
    first_name='Test',
    last_name='Doctor'
)
clinician_id = result['user_id']
print(f"Created clinician: {clinician_id}")

# Create patient
result = db.create_patient(
    name='John Doe',
    date_of_birth=date(1965, 3, 15),
    gender='Male',
    clinician_id=clinician_id,
    email='john@email.com',
    phone='555-1234'
)
patient_code = result['patient_code']
print(f"Created patient: {patient_code}")
```

Run:
```bash
cd backend
python
>>> exec(open('setup_test_data.py').read())
```

---

## Test Endpoints

### Test 1: Single Patient Prediction

```bash
curl -X POST http://localhost:5000/api/predict-patient \
  -H "Content-Type: application/json" \
  -d '{
    "patient_code": "PAT-0001",
    "clinician_id": 1,
    "save_to_db": true,
    "save_plots": false,
    "top_k": 10
  }'
```

Expected response (200 OK):
```json
{
  "prediction_id": "PRED-PAT-0001-XXXXXXXX",
  "patient_code": "PAT-0001",
  "overall_risk_score": 0.72,
  "overall_risk_level": "High",
  "risk_scores": [...]
}
```

### Test 2: Get Prediction History

```bash
curl http://localhost:5000/api/patient-predictions/PAT-0001?clinician_id=1&limit=10
```

Expected response (200 OK):
```json
{
  "patient_code": "PAT-0001",
  "prediction_count": 1,
  "predictions": [...]
}
```

### Test 3: Service Health

```bash
curl http://localhost:5000/api/predict/health
```

---

## Python Test Script

```python
"""
Test script for prediction API
"""
import requests
import json

BASE_URL = "http://localhost:5000/api"

# Test parameters
PATIENT_CODE = "PAT-0001"
CLINICIAN_ID = 1

# Test 1: Health check
print("Test 1: Health Check")
response = requests.get(f"{BASE_URL}/predict/health")
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}\n")

# Test 2: Make prediction
print("Test 2: Make Prediction")
payload = {
    "patient_code": PATIENT_CODE,
    "clinician_id": CLINICIAN_ID,
    "save_to_db": True,
    "save_plots": False,
    "top_k": 10
}
response = requests.post(f"{BASE_URL}/predict-patient", json=payload)
print(f"Status: {response.status_code}")
if response.status_code == 200:
    data = response.json()
    print(f"Risk Level: {data['overall_risk_level']}")
    print(f"Risk Score: {data['overall_risk_score']:.2%}")
    print(f"Confidence: {data['confidence']:.2%}")
    print(f"Top factors: {', '.join([f['feature'] for f in data['shap_values'][:3]])}")
else:
    print(f"Error: {response.json()}")
print()

# Test 3: Get history
print("Test 3: Get Prediction History")
response = requests.get(
    f"{BASE_URL}/patient-predictions/{PATIENT_CODE}",
    params={"clinician_id": CLINICIAN_ID, "limit": 10}
)
print(f"Status: {response.status_code}")
if response.status_code == 200:
    data = response.json()
    print(f"Total predictions: {data['prediction_count']}")
else:
    print(f"Error: {response.json()}")
```

Run:
```bash
python test_prediction_api.py
```

---

## React Frontend Integration

### Install Dependencies

```bash
npm install axios
```

### Import and Use

```typescript
// In your component
import { usePatientPrediction, PredictionResultsDisplay } from './utils/predictionAPI';

export function MyPredictionComponent() {
  const { predict, prediction, loading, error } = usePatientPrediction();
  
  const handlePredict = async () => {
    await predict('PAT-0001', 1);  // patient_code, clinician_id
  };
  
  return (
    <div>
      <button onClick={handlePredict} disabled={loading}>
        {loading ? 'Running...' : 'Predict Risk'}
      </button>
      <PredictionResultsDisplay prediction={prediction} loading={loading} error={error} />
    </div>
  );
}
```

---

## Troubleshooting

### Error: "Model is not available"
- Check backend logs for model loading errors
- Verify BEHRT_MODEL_PATH in config.py points to correct file
- Ensure model file exists: `backend/src/utils/behrt_model.pth`

### Error: "Patient with code 'PAT-0001' not found"
- Create test patient first (see "Create Test Data" section)
- Verify patient_code format (should be PAT-XXXX)
- Check patient exists in database: 
  ```sql
  SELECT * FROM patients WHERE patient_code = 'PAT-0001';
  ```

### Error: "Clinician ID X is invalid or inactive"
- Verify clinician exists in database:
  ```sql
  SELECT * FROM users WHERE id = 1;
  ```
- Check is_active flag is True
- Create test clinician if needed

### Slow predictions (>5 seconds)
- Disable SHAP plots: `"save_plots": false`
- Check CPU usage, consider GPU for inference
- Ensure vocabulary file is loaded (check logs)

### Database connection errors
- Verify MySQL is running: `sudo systemctl status mysql`
- Check DATABASE_URL in .env file
- Test connection:
  ```python
  from db_models import SessionLocal
  session = SessionLocal()
  session.execute("SELECT 1")
  session.close()
  ```

---

## Performance Metrics

### Typical Latencies (on CPU)
- Clinician validation: ~5ms
- Patient lookup: ~10ms
- Input preparation: ~2ms
- Model inference: ~150ms
- SHAP explanation: ~2000ms (optional)
- Database save: ~20ms

**Total: 180ms without SHAP, ~2200ms with SHAP**

### Typical Latencies (on GPU)
- Model inference: ~30ms
- SHAP explanation: ~500ms (optional)

**Total: 60ms without SHAP, ~600ms with SHAP**

---

## Database Queries

### Recent Predictions
```sql
SELECT 
  p.id, 
  pt.patient_code, 
  p.risk_score, 
  p.risk_level, 
  p.created_at
FROM predictions p
JOIN patients pt ON p.patient_id = pt.id
ORDER BY p.created_at DESC
LIMIT 10;
```

### High-Risk Patients (Last 7 Days)
```sql
SELECT 
  pt.patient_code, 
  pt.name, 
  p.risk_score, 
  p.risk_level, 
  p.created_at
FROM predictions p
JOIN patients pt ON p.patient_id = pt.id
WHERE p.created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
  AND p.risk_level IN ('High', 'Critical')
ORDER BY p.created_at DESC;
```

### Prediction History by Clinician
```sql
SELECT 
  u.username, 
  COUNT(p.id) as prediction_count, 
  MAX(p.created_at) as last_prediction
FROM predictions p
JOIN users u ON p.created_by = u.id
GROUP BY u.id, u.username
ORDER BY prediction_count DESC;
```

---

## Next Steps

1. **Deploy to Production**
   - Use proper database credentials
   - Enable HTTPS for API
   - Implement JWT authentication
   - Setup request logging and monitoring

2. **Optimize Performance**
   - Setup GPU inference for speed
   - Implement caching for repeated predictions
   - Use async job queue for batch predictions

3. **Add Monitoring**
   - Track prediction latency and success rates
   - Monitor model accuracy over time
   - Alert on prediction failures

4. **Extend Functionality**
   - Batch predictions endpoint
   - Trend analysis (compare predictions over time)
   - Export reports in PDF/Excel
   - Integration with EHR systems

---

**Last Updated**: 2024-06-07  
**Status**: Ready for Testing
