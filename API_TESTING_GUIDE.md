# API Testing Guide - cURL Examples

Quick reference for testing all backend endpoints with cURL commands.

## Setup

Before running any commands:

1. **Start Backend**
   ```bash
   cd backend
   python main.py
   ```

2. **Verify Backend is Running**
   ```bash
   curl http://localhost:5000/health
   ```

---

## Health Check & Info

### 1. Health Status
```bash
curl http://localhost:5000/health
```

Response:
```json
{
  "status": "healthy",
  "api": "CVD Risk Prediction API",
  "version": "1.0.0",
  "models_loaded": []
}
```

### 2. API Information
```bash
curl http://localhost:5000/
```

Response:
```json
{
  "message": "CVD Risk Prediction API",
  "version": "1.0.0",
  "docs": "/docs",
  "health": "/health"
}
```

---

## Patient Management

### 3. Create Patient
```bash
curl -X POST "http://localhost:5000/api/patients" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Smith",
    "age": 55,
    "gender": "Male",
    "medicalConditions": ["Hypertension", "Type 2 Diabetes"],
    "currentMedications": ["Lisinopril", "Metformin"],
    "labResults": {
      "totalCholesterol": 240,
      "bloodPressure": "140/90",
      "fastingGlucose": 130,
      "triglycerides": 200,
      "ldlCholesterol": 160,
      "hdlCholesterol": 35,
      "hemoglobinA1c": 7.5
    }
  }'
```

Save the returned `id` (e.g., `P1A2B3C4D5E6F`) for use in prediction commands.

### 4. List All Patients
```bash
curl http://localhost:5000/api/patients
```

### 5. Get Patient by ID
```bash
curl "http://localhost:5000/api/patients/{patient_id}"
```

Replace `{patient_id}` with actual ID from step 3.

### 6. Update Patient
```bash
curl -X PUT "http://localhost:5000/api/patients/{patient_id}" \
  -H "Content-Type: application/json" \
  -d '{
    "age": 56,
    "medicalConditions": ["Hypertension", "Type 2 Diabetes", "Obesity"]
  }'
```

---

## Predictions

**Important:** Use the `patient_id` from the patient creation step. Let's assume it's `P1234567890AB`.

### 7. BEHRT Prediction
```bash
curl -X POST "http://localhost:5000/api/predictions/behrt?patient_id=P1234567890AB"
```

Response includes:
- `riskScore` - Score between 0-1
- `riskLevel` - "Low", "Medium", "High", or "Critical"
- `shapValues` - Feature importance
- `explanation` - Human-readable explanation

### 8. RNN Prediction
```bash
curl -X POST "http://localhost:5000/api/predictions/rnn?patient_id=P1234567890AB"
```

### 9. Logistic Regression Prediction
```bash
curl -X POST "http://localhost:5000/api/predictions/logistic?patient_id=P1234567890AB"
```

### 10. Get Prediction History for Patient
```bash
curl "http://localhost:5000/api/predictions/P1234567890AB/history"
```

Returns all predictions made for this patient.

### 11. Get All Predictions (Last 100)
```bash
curl "http://localhost:5000/api/predictions"
```

---

## Model Metrics

### 12. Get All Model Metrics
```bash
curl "http://localhost:5000/api/metrics/all"
```

Response:
```json
[
  {
    "model": "BEHRT",
    "accuracy": 0.87,
    "auc": 0.91,
    "precision": 0.89,
    "recall": 0.84,
    "f1Score": 0.86
  },
  ...
]
```

### 13. Get Model Comparison
```bash
curl "http://localhost:5000/api/metrics/comparison"
```

Shows best performing model for each metric.

### 14. Get Specific Model Metrics
```bash
curl "http://localhost:5000/api/metrics/BEHRT"
```

---

## SHAP Explanations

**Important:** Use the `prediction_id` from a previous prediction (returned in response).

### 15. Get SHAP Explanation
```bash
curl "http://localhost:5000/api/explanations/{prediction_id}"
```

Response includes:
- SHAP values for each feature
- Feature directions (positive/negative/neutral)
- Risk score and level

### 16. Get SHAP Chart Data
```bash
curl "http://localhost:5000/api/explanations/{prediction_id}/chart"
```

Returns data formatted for visualization.

### 17. Get Prediction Summary
```bash
curl "http://localhost:5000/api/explanations/{prediction_id}/summary"
```

Shows top increasing and decreasing factors for that prediction.

---

## Records & Export

### 18. Save Prediction Record
```bash
curl -X POST "http://localhost:5000/api/records/predictions" \
  -H "Content-Type: application/json" \
  -d '{
    "id": "REC123456789",
    "patientId": "P1234567890AB",
    "patientName": "John Smith",
    "prediction": {
      "id": "PRED1A2B3C4D5",
      "patientId": "P1234567890AB",
      "riskScore": 0.75,
      "riskLevel": "High",
      "probability": 0.75,
      "confidence": 0.92,
      "model": "BEHRT",
      "timestamp": "2024-01-15T10:30:00",
      "shapValues": [],
      "explanation": "Patient has high CVD risk"
    },
    "timestamp": "2024-01-15T10:30:00",
    "notes": "Initial screening"
  }'
```

### 19. Get All Saved Records
```bash
curl "http://localhost:5000/api/records/predictions"
```

### 20. Export as CSV
```bash
curl "http://localhost:5000/api/records/export?format=csv" \
  -o predictions.csv
```

File `predictions.csv` will be saved with all predictions.

### 21. Export as JSON
```bash
curl "http://localhost:5000/api/records/export?format=json" \
  -o predictions.json
```

File `predictions.json` will be saved with all predictions.

---

## Complete Workflow Example

### Create a Patient
```bash
RESPONSE=$(curl -s -X POST "http://localhost:5000/api/patients" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Jane Doe",
    "age": 62,
    "gender": "Female",
    "medicalConditions": ["Hypertension"],
    "currentMedications": ["Amlodipine"],
    "labResults": {
      "totalCholesterol": 220,
      "bloodPressure": "135/85",
      "fastingGlucose": 110,
      "triglycerides": 170,
      "ldlCholesterol": 140,
      "hdlCholesterol": 45,
      "hemoglobinA1c": 6.2
    }
  }')

echo $RESPONSE
```

### Extract Patient ID (jq required: `brew install jq` or `choco install jq`)
```bash
PATIENT_ID=$(echo $RESPONSE | jq -r '.id')
echo "Patient ID: $PATIENT_ID"
```

### Make Prediction
```bash
PRED_RESPONSE=$(curl -s -X POST \
  "http://localhost:5000/api/predictions/behrt?patient_id=$PATIENT_ID")

echo $PRED_RESPONSE
```

### Get Explanation
```bash
PREDICTION_ID=$(echo $PRED_RESPONSE | jq -r '.id')
curl "http://localhost:5000/api/explanations/$PREDICTION_ID"
```

---

## Using Postman

1. **Import Collection** - Copy any command URL to Postman
2. **Set Method** - Select GET/POST as shown
3. **Add Headers** - `Content-Type: application/json`
4. **Add Body** - Paste the JSON for POST requests
5. **Send** - Click Send button

---

## Troubleshooting cURL Commands

### bash: curl: command not found
**Solution:** 
- Windows: Use PowerShell or install Git Bash
- Mac/Linux: Already included

### {"detail":"Not Found"}
**Solution:** Check the endpoint URL and patient_id are correct

### {"detail":"Patient not found"}
**Solution:** Use the correct `patient_id` from Create Patient response

### Connection refused
**Solution:** Ensure backend is running: `python main.py`

---

## Tips for Testing

### 1. Pretty Print JSON (requires jq)
```bash
curl "http://localhost:5000/api/patients" | jq .
```

### 2. Save Response to File
```bash
curl "http://localhost:5000/api/patients" > patients.json
```

### 3. View Response Headers
```bash
curl -i "http://localhost:5000/api/patients"
```

### 4. Measure Response Time
```bash
curl -w "@curl-format.txt" -o /dev/null -s "http://localhost:5000/patients"
```

### 5. Test with Different Data
Create another patient with different risk factors:
- Low risk: Age 40, normal cholesterol, normal glucose
- High risk: Age 70, high cholesterol, high glucose

---

## API Response Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request (bad data) |
| 404 | Not Found (patient doesn't exist) |
| 500 | Server Error |

---

## Next Steps

After testing all endpoints:

1. ✅ Verify backend responds to all requests
2. ✅ Check SHAP values are returned
3. ✅ Test exporting data in both formats
4. ✅ Try with various patient risk profiles

Then connect from your frontend React components!

---

## Frontend Integration

Once backend is tested, use these in your React components:

```typescript
// From src/utils/api.ts

// Create patient
const response = await patientAPI.createPatient(patientData);

// Make prediction
const prediction = await predictionAPI.predictCVDRisk(patientId);

// Export data
const blob = await recordsAPI.exportPredictions('csv');
```

All requests automatically route to `http://localhost:5000/api`!
