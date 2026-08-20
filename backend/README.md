# CVD Risk Prediction Backend

FastAPI-based backend for the CVD Risk Prediction System that integrates machine learning models (BEHRT, RNN, LSTM) with a comprehensive API for patient data management and risk predictions.

## Features

- 🏥 Patient data management
- 🤖 Multiple ML models (BEHRT, RNN, Logistic Regression)
- 📊 SHAP-based model interpretability
- 💾 SQLite/PostgreSQL database support
- 🔐 CORS enabled for frontend integration
- 📈 Prediction history and records management
- 📥 CSV and JSON export functionality
- 🏥 REST API with comprehensive endpoints

## Prerequisites

- Python 3.8+
- PyTorch
- scikit-learn
- FastAPI
- SQLAlchemy

## Installation

### 1. Create Virtual Environment

```bash
cd backend
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your configuration
# Default settings work for development
```

### 4. Prepare Model Files

Ensure the following files are in the `../src/utils/` directory:
- `behrt_model.pth` - BEHRT model weights
- `rnn_model.pth` - RNN model weights
- `lstm_model.pth` - LSTM model weights
- `scaler.pkl` - Feature scaler (optional)
- `vocabulary.pkl` - Vocabulary mapping (optional)

Note: If these files don't exist, the backend will still run with mock predictions for testing.

## Running the Server

```bash
# Development (with auto-reload)
python main.py

# Or using uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 5000
```

The API will be available at: `http://localhost:5000`

## API Endpoints

### Patients
- `POST /api/patients` - Create a new patient
- `GET /api/patients` - List all patients
- `GET /api/patients/{patient_id}` - Get patient details
- `PUT /api/patients/{patient_id}` - Update patient information

### Predictions
- `POST /api/predictions/behrt` - BEHRT model prediction
- `POST /api/predictions/rnn` - RNN model prediction
- `POST /api/predictions/logistic` - Logistic Regression prediction
- `GET /api/predictions/{patient_id}/history` - Get prediction history
- `GET /api/predictions` - Get all predictions

### Metrics & Comparison
- `GET /api/metrics/all` - Get all model metrics
- `GET /api/metrics/comparison` - Get model comparison data
- `GET /api/metrics/{model_name}` - Get specific model metrics

### Explanations (SHAP)
- `GET /api/explanations/{prediction_id}` - Get SHAP explanation
- `GET /api/explanations/{prediction_id}/chart` - Get chart-ready SHAP data
- `GET /api/explanations/{prediction_id}/summary` - Get prediction summary

### Records & Export
- `POST /api/records/predictions` - Save prediction record
- `GET /api/records/predictions` - Get all saved records
- `GET /api/records/export?format=json|csv` - Export predictions

### Health & Info
- `GET /health` - Health check
- `GET /` - API information
- `GET /docs` - Interactive API documentation (Swagger UI)

## API Request Examples

### Create Patient
```bash
curl -X POST "http://localhost:5000/api/patients" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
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

### Get BEHRT Prediction
```bash
curl -X POST "http://localhost:5000/api/predictions/behrt?patient_id=P123456789ABC"
```

### Get Model Metrics
```bash
curl "http://localhost:5000/api/metrics/all"
```

### Export Predictions
```bash
curl "http://localhost:5000/api/records/export?format=csv" \
  -o predictions.csv
```

## Database Schema

### Tables
- **patients** - Patient demographic and lab data
- **predictions** - Model predictions and SHAP values
- **prediction_records** - Saved prediction records
- **model_metrics** - Pre-computed model performance metrics

## Architecture

```
backend/
├── main.py              # FastAPI application entry point
├── config.py            # Configuration settings
├── models.py            # SQLAlchemy database models
├── schemas.py           # Pydantic request/response schemas
├── database.py          # Database session management
├── ml_service.py        # ML model management and inference
├── routes/
│   ├── patients.py      # Patient management endpoints
│   ├── predictions.py   # Prediction endpoints
│   ├── metrics.py       # Model metrics endpoints
│   ├── explanations.py  # SHAP explanation endpoints
│   └── records.py       # Records and export endpoints
├── requirements.txt     # Python dependencies
├── .env.example         # Environment template
└── README.md            # This file
```

## Development

### Running Tests
```bash
pytest tests/
```

### Code Style
The project follows PEP 8 conventions. Use:
```bash
black .
flake8 .
```

## Troubleshooting

### Model Files Not Found
If you see warnings about missing `.pth` or `.pkl` files, the backend will use mock predictions. Place the actual model files in `../src/utils/` to use real models.

### Database Locked Error
If using SQLite with concurrent requests, upgrade to PostgreSQL:
```
DATABASE_URL=postgresql://user:password@localhost:5432/cvd_predictions
```

### CORS Errors
Ensure `FRONTEND_URL` in `.env` matches your frontend's address. Default is `http://localhost:5173` (Vite dev server).

## Production Deployment

### Using Gunicorn
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 main:app
```

### Using Docker
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "5000"]
```

### Environment Variables (Production)
```
DATABASE_URL=postgresql://user:password@host:5432/cvd_predictions
JWT_SECRET_KEY=your_super_secure_secret_key
ENVIRONMENT=production
FRONTEND_URL=https://yourdomain.com
```

## API Documentation

Once the server is running, visit `http://localhost:5000/docs` for interactive Swagger UI documentation.

## Contributing

Contributions are welcome! Please ensure:
- Code follows PEP 8 style guide
- All endpoints are documented
- Database models are updated as needed

## License

This project is confidential and proprietary.

## Support

For issues or questions, contact the development team.
