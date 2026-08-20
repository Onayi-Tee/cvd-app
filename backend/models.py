from sqlalchemy import Column, String, Integer, Float, DateTime, Boolean, Text, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class PatientModel(Base):
    __tablename__ = "patients"
    
    id = Column(String, primary_key=True)
    name = Column(String)
    age = Column(Integer)
    gender = Column(String)
    assigned_clinician = Column(String, nullable=True)
    visit_date = Column(String, nullable=True)
    medical_conditions = Column(JSON, default=list)
    current_medications = Column(JSON, default=list)
    history = Column(JSON, default=list)  # sequence of medical/vocab codes for models
    total_cholesterol = Column(Float)
    blood_pressure = Column(String)
    fasting_glucose = Column(Float)
    triglycerides = Column(Float, nullable=True)
    ldl_cholesterol = Column(Float, nullable=True)
    hdl_cholesterol = Column(Float, nullable=True)
    hemoglobin_a1c = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class PredictionModel(Base):
    __tablename__ = "predictions"
    
    id = Column(String, primary_key=True)
    patient_id = Column(String, ForeignKey("patients.id"))
    risk_score = Column(Float)
    risk_level = Column(String)  # Low, Medium, High, Critical
    probability = Column(Float)
    confidence = Column(Float)
    model_name = Column(String)  # BEHRT, RNN, LSTM, LogisticRegression
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    shap_values = Column(JSON)
    explanation = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class PredictionRecordModel(Base):
    __tablename__ = "prediction_records"
    
    id = Column(String, primary_key=True)
    patient_id = Column(String, ForeignKey("patients.id"))
    patient_name = Column(String)
    prediction_id = Column(String, ForeignKey("predictions.id"))
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class ModelMetricsModel(Base):
    __tablename__ = "model_metrics"
    
    id = Column(String, primary_key=True)
    model_name = Column(String, unique=True)
    accuracy = Column(Float)
    auc = Column(Float)
    precision = Column(Float)
    recall = Column(Float)
    f1_score = Column(Float)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
