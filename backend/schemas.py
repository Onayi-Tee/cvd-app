from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

# Lab Results
class LabResults(BaseModel):
    totalCholesterol: float
    bloodPressure: str
    fastingGlucose: float
    triglycerides: Optional[float] = None
    ldlCholesterol: Optional[float] = None
    hdlCholesterol: Optional[float] = None
    hemoglobinA1c: Optional[float] = None

# Patient
class PatientCreate(BaseModel):
    name: str
    age: int
    gender: str
    medicalConditions: List[str] = []
    currentMedications: List[str] = []
    history: List[str] = []  # codes for sequence models
    labResults: LabResults

class PatientUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    medicalConditions: Optional[List[str]] = None
    currentMedications: Optional[List[str]] = None
    history: Optional[List[str]] = None
    lab_results: Optional[LabResults] = None

class Patient(PatientCreate):
    id: str
    createdAt: datetime

# SHAP Values
class SHAPValue(BaseModel):
    feature: str
    value: float
    impact: float
    direction: str

# Prediction
class PredictionCreate(BaseModel):
    patientId: str

class Prediction(BaseModel):
    id: str
    patientId: str
    riskScore: float
    riskLevel: str
    probability: float
    confidence: float
    model: str
    timestamp: datetime
    shapValues: List[SHAPValue]
    explanation: str

# Prediction Record
class PredictionRecord(BaseModel):
    id: str
    patientId: str
    patientName: str
    prediction: Prediction
    timestamp: datetime
    notes: Optional[str] = None

# Model Metrics
class ModelMetrics(BaseModel):
    model: str
    accuracy: float
    auc: float
    precision: float
    recall: float
    f1Score: float

# Responses
class SuccessResponse(BaseModel):
    success: bool
    message: str
    data: Optional[dict] = None

class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    details: Optional[str] = None
