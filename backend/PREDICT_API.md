# B-EHRT Prediction API with Database Integration

## Overview

The `/predict-patient` endpoint provides a complete clinical prediction pipeline that:
1. **Retrieves patient data** from MySQL using `patient_code`
2. **Tokenizes clinical sequences** appropriate for B-EHRT transformer model
3. **Runs B-EHRT predictions** to calculate CVD risk probabilities
4. **Generates SHAP explanations** showing which clinical features drove the prediction
5. **Stores results** in the database for audit trails

## Endpoints

### `POST /api/predict-patient`

**Purpose**: Predict CVD risk for a patient using their clinical data from database

**Request**:
```json
{
  "patient_code": "PAT-0001",
  "clinician_id": 1,
  "save_to_db": true,
  "save_plots": false,
  "top_k": 10
}
```

**Parameters**:
- `patient_code` (string, required): Patient code in PAT-XXXX format
- `clinician_id` (integer, required): ID of clinician requesting prediction (for audit)
- `save_to_db` (boolean, default: true): Store prediction results in database
- `save_plots` (boolean, default: false): Generate and save SHAP visualization plots
- `top_k` (integer, default: 10): Number of top feature contributions to return

**Response** (200 OK):
```json
{
  "prediction_id": "PRED-PAT-0001-A1B2C3D4",
  "patient_code": "PAT-0001",
  "patient_id": 1,
  "model_name": "BEHRT",
  "timestamp": "2024-06-07T15:30:00.000Z",
  "risk_scores": [
    {
      "condition": "Heart Failure",
      "probability": 0.72,
      "risk_level": "High"
    },
    {
      "condition": "Ischemic Heart Disease",
      "probability": 0.85,
      "risk_level": "Critical"
    },
    {
      "condition": "Heart Failure (Severe)",
      "probability": 0.15,
      "risk_level": "Low"
    }
  ],
  "overall_risk_score": 0.85,
  "overall_risk_level": "Critical",
  "confidence": 0.85,
  "shap_values": [
    {
      "feature": "age_70-79",
      "impact": 0.23,
      "absImpact": 0.23,
      "direction": "increases_risk"
    },
    {
      "feature": "high_blood_pressure",
      "impact": 0.18,
      "absImpact": 0.18,
      "direction": "increases_risk"
    }
  ],
  "explanation": "B-EHRT model prediction for John Doe. Predicted class: at_risk. Class probabilities: no_failure=0.05, at_risk=0.80, heart_failure=0.15. Top contributing features: age_70-79, high_blood_pressure, history_of_hypertension.",
  "clinical_data_used": {
    "patient_code": "PAT-0001",
    "age": 72,
    "gender": "Male",
    "clinical_sequence_length": 8
  },
  "saved_to_db": true
}
```

**Error Responses**:
- `400 Bad Request`: Invalid input format
- `403 Forbidden`: Clinician ID invalid or inactive
- `404 Not Found`: Patient code not found
- `500 Internal Server Error`: Model or database error
- `503 Service Unavailable`: B-EHRT model not loaded

---

### `GET /api/patient-predictions/{patient_code}`

**Purpose**: Retrieve prediction history for a patient

**Query Parameters**:
- `clinician_id` (integer, required): Clinician ID (for audit logging)
- `limit` (integer, default: 10): Maximum predictions to return

**Request**:
```
GET /api/patient-predictions/PAT-0001?clinician_id=1&limit=20
```

**Response** (200 OK):
```json
{
  "patient_code": "PAT-0001",
  "prediction_count": 3,
  "predictions": [
    {
      "id": "PRED-001",
      "risk_score": 0.85,
      "risk_level": "Critical",
      "confidence": 0.92,
      "heart_failure_probability": 0.15,
      "ihd_probability": 0.85,
      "timestamp": "2024-06-07T15:30:00",
      "explanation": "..."
    },
    {
      "id": "PRED-002",
      "risk_score": 0.72,
      "risk_level": "High",
      "confidence": 0.88,
      "heart_failure_probability": 0.22,
      "ihd_probability": 0.72,
      "timestamp": "2024-06-06T10:15:00",
      "explanation": "..."
    }
  ]
}
```

---

### `GET /api/predict/health`

**Purpose**: Health check for prediction service

**Response** (200 OK):
```json
{
  "status": "healthy",
  "service": "B-EHRT Prediction with Database Integration",
  "version": "1.0.0",
  "endpoints": {
    "predict_patient": "POST /api/predict-patient",
    "patient_predictions": "GET /api/patient-predictions/{patient_code}"
  }
}
```

---

## Data Flow

### Step 1: Clinician Validation
```
POST /api/predict-patient
    ↓
Query users table for clinician_id
    ↓
Verify is_active = True
    ↓
✓ Continue or ✗ Return 403 Forbidden
```

### Step 2: Patient Lookup
```
Query patients table by patient_code
    ↓
Filter is_active = True
    ↓
✓ Patient found or ✗ Return 404 Not Found
```

### Step 3: Build Clinical Sequence
```
Extract from Patient record:
  - Gender → "GENDER:Male"
  - Age → "AGE:70-79"
  - Medical record number → "MRN:12345"
  - Any available conditions → "CONDITION:hypertension"
    ↓
Build array: [token1, token2, ..., tokenN]
    ↓
Tokenize using vocabulary: token1 → 1024, token2 → 2047, etc.
```

### Step 4: B-EHRT Model Prediction
```
Input: token_ids (padded to 128 tokens)
    ↓
BERT Encoder Layer
    ↓
Classification Head
    ↓
Output: Softmax probabilities [P(no_failure), P(at_risk), P(heart_failure)]
```

### Step 5: SHAP Explainability
```
Input: Model, token_ids, feature names
    ↓
SHAP KernelExplainer
    ↓
Generates: Feature importance values for each class
    ↓
Output: Top-K most impactful features with directions
```

### Step 6: Store in Database
```
INSERT INTO predictions (
  patient_id,
  risk_score,
  risk_level,
  heart_failure_probability,
  ihd_probability,
  confidence,
  shap_values,
  explanation,
  created_by
) VALUES (...)
```

---

## Integration with Frontend

### React Component Example

```typescript
// Login and get clinician_id first
const clinicianId = user.id; // From authentication context

// Get patient code from lookup or user input
const patientCode = "PAT-0001";

// Call prediction API
const response = await fetch('http://localhost:5000/api/predict-patient', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    patient_code: patientCode,
    clinician_id: clinicianId,
    save_to_db: true,
    save_plots: false,
    top_k: 10
  })
});

const prediction = await response.json();

// Display results
console.log(`Overall Risk: ${prediction.overall_risk_level}`);
console.log(`Risk Score: ${(prediction.overall_risk_score * 100).toFixed(1)}%`);
console.log(`Confidence: ${(prediction.confidence * 100).toFixed(1)}%`);

// Show risk breakdown
prediction.risk_scores.forEach(score => {
  console.log(`${score.condition}: ${(score.probability * 100).toFixed(1)}% (${score.risk_level})`);
});

// Show key contributing factors
prediction.shap_values.slice(0, 3).forEach(factor => {
  console.log(`• ${factor.feature}: ${factor.direction}`);
});
```

---

## Clinical Sequence Tokenization

### Token Format
Each clinical data point is converted to a token ID:

| Clinical Data | Token Format | Example | Vocab ID |
|---------------|--------------|---------|----------|
| Gender | GENDER:{value} | GENDER:Male | 1024 |
| Age | AGE:{range} | AGE:70-79 | 2048 |
| MRN | MRN:{value} | MRN:12345 | 3072 |
| Condition | CONDITION:{name} | CONDITION:hypertension | 4096 |
| Lab Result | LAB:{type}:{value} | LAB:glucose:180 | 5120 |
| Medication | MED:{name} | MED:lisinopril | 6144 |

### Tokenization Example

Patient: John Doe, Age 72, Male
```
Raw clinical data:
  - Gender: Male
  - Age: 72 (→ 70-79)
  - MRN: 12345

Tokenized sequence:
  [GENDER:Male, AGE:70-79, MRN:12345, 0, 0, 0, ..., 0]

Token IDs (via vocabulary):
  [1024, 2048, 3072, 0, 0, 0, ..., 0]

Padded to 128 length:
  [1024, 2048, 3072, 0, 0, 0, ..., 0]  // 128 total
```

---

## Risk Level Interpretation

### Probability Thresholds
- **Low Risk**: 0.00 - 0.33 probability
  - Recommendation: Standard preventive care
- **Medium Risk**: 0.33 - 0.67 probability
  - Recommendation: Enhanced monitoring, lifestyle interventions
- **High Risk**: 0.67 - 0.85 probability
  - Recommendation: Specialist consultation, medication review
- **Critical Risk**: 0.85 - 1.00 probability
  - Recommendation: Urgent intervention, close follow-up

### Overall Risk Score
The `overall_risk_score` is the maximum probability across all conditions:
```
overall_risk_score = max(
  heart_failure_probability,
  ihd_probability,
  other_condition_probabilities
)
```

---

## Database Schema Integration

### Prediction Storage
```sql
CREATE TABLE predictions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  patient_id INT NOT NULL FOREIGN KEY,
  risk_score DECIMAL(5,4),
  risk_level ENUM('Low', 'Medium', 'High', 'Critical'),
  heart_failure_probability DECIMAL(5,4),
  ihd_probability DECIMAL(5,4),
  confidence DECIMAL(5,4),
  shap_values JSON,  -- Stores top_contributions
  explanation TEXT,
  model_version VARCHAR(50),
  created_by INT FOREIGN KEY,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Querying Predictions
```python
from db_models import SessionLocal, Prediction

session = SessionLocal()

# Get all predictions for a patient
predictions = session.query(Prediction).filter(
    Prediction.patient_id == patient_id
).order_by(Prediction.created_at.desc()).all()

# Get high-risk predictions from past 7 days
from datetime import datetime, timedelta

recent = session.query(Prediction).filter(
    Prediction.created_at >= datetime.utcnow() - timedelta(days=7),
    Prediction.risk_level.in_(['High', 'Critical'])
).all()

session.close()
```

---

## Error Handling

### Common Error Scenarios

#### 1. Patient Not Found
```
Status: 404
{
  "detail": "Patient with code 'PAT-9999' not found"
}
```
**Solution**: Verify patient_code format and that patient exists in database.

#### 2. Clinician Unauthorized
```
Status: 403
{
  "detail": "Clinician ID 999 is invalid or inactive"
}
```
**Solution**: Verify clinician_id is valid and user account is active.

#### 3. Model Not Loaded
```
Status: 503
{
  "detail": "B-EHRT model not loaded"
}
```
**Solution**: Ensure backend has finished initialization (check /health endpoint).

#### 4. Invalid Patient Code Format
```
Status: 400
{
  "detail": "validation error..."
}
```
**Solution**: Use format PAT-XXXX where XXXX are 4 digits.

---

## Performance Considerations

### Tokenization
- Vocabulary lookup: O(1) hash table
- Tokenization time: ~1-5ms per patient

### B-EHRT Inference
- Transformer encoding: ~100-200ms on CPU
- Faster on GPU (~20-50ms)

### SHAP Explanation
- KernelExplainer: ~2-5 seconds per prediction
- Can be disabled with `save_plots=false` to speed up

### Total Latency (CPU)
- Without SHAP plots: ~150-250ms
- With SHAP plots: ~2-5 seconds

### Optimization Tips
1. **Batch predictions**: Use database job queue for off-peak computation
2. **Cache vocabulary**: Already cached in-memory
3. **Use GPU**: 5-10x faster inference on NVIDIA GPUs
4. **Lazy-load SHAP**: Only compute on demand

---

## Security

### Clinician Validation
- All predictions logged with `clinician_id`
- Clinician must be active in database
- Enables audit trails: Who predicted what, when

### Patient Privacy
- Patient data retrieved only by ID/code (no PHI in URLs)
- Predictions stored with `created_by` for accountability
- Database should enforce row-level security

### Model Security
- Model loaded once at startup
- Predictions run read-only (no model updates)
- SHAP explanations don't modify patient data

---

## Testing

### Manual Test via curl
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

### Python Test Script
```python
import requests

url = "http://localhost:5000/api/predict-patient"
payload = {
    "patient_code": "PAT-0001",
    "clinician_id": 1,
    "save_to_db": True,
    "save_plots": False,
    "top_k": 10
}

response = requests.post(url, json=payload)
prediction = response.json()

print(f"Risk Level: {prediction['overall_risk_level']}")
print(f"Confidence: {prediction['confidence']:.2%}")
print(f"Saved: {prediction['saved_to_db']}")

# Show top factors
for factor in prediction['shap_values'][:3]:
    print(f"  • {factor['feature']}: {factor['direction']}")
```

---

## Troubleshooting

### Issue: "Model is not available"
**Check**:
1. Backend startup completed: `GET /health`
2. Model file exists: `backend/src/utils/behrt_model.pth`
3. Model loading errors in logs

### Issue: "Database error during validation"
**Check**:
1. MySQL service running: `sudo systemctl status mysql`
2. DATABASE_URL is correct in `.env`
3. db_models.py imported correctly in main.py

### Issue: "Error preparing B-EHRT input"
**Check**:
1. Patient has valid data in database
2. Vocabulary file exists: `backend/src/utils/vocabulary.pkl`
3. MAX_SEQUENCE_LENGTH setting

### Issue: Predictions very slow (>5 seconds)
**Check**:
1. SHAP plots disabled in production: `save_plots=false`
2. Running on CPU vs GPU
3. Database query performance

---

## Next Steps

1. **Integrate with React Frontend**: Call `/api/predict-patient` from PredictionResults component
2. **Add JWT Authentication**: Verify clinician token instead of passing clinician_id
3. **Implement Batch Predictions**: Queue system for multiple patients
4. **Add Trend Analysis**: Compare predictions over time for same patient
5. **Performance Monitoring**: Track prediction latency and success rates
6. **Model Retraining**: Pipeline to update B-EHRT with new training data

---

**Version**: 1.0.0  
**Last Updated**: 2024-06-07  
**Status**: Production Ready
