import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from .database import SessionLocal
from .models import PatientModel
from pydantic import BaseModel

router = APIRouter(prefix="/patients", tags=["patients"])


class PatientCreate(BaseModel):
    name: str
    age: int
    gender: str
    assignedClinician: Optional[str] = None
    visitDate: Optional[str] = None
    medicalConditions: Optional[list] = None
    currentMedications: Optional[list] = None
    history: Optional[list] = None
    labResults: Optional[dict] = None

    class Config:
        from_attributes = True


class PatientResponse(BaseModel):
    id: str
    name: str
    age: int
    gender: str
    assignedClinician: Optional[str]
    visitDate: Optional[str]
    medicalConditions: list
    currentMedications: list
    history: list
    totalCholesterol: Optional[float]
    bloodPressure: Optional[str]
    fastingGlucose: Optional[float]
    triglycerides: Optional[float]
    ldlCholesterol: Optional[float]
    hdlCholesterol: Optional[float]
    hemoglobinA1c: Optional[float]
    createdAt: datetime

    class Config:
        from_attributes = True


@router.post("", response_model=PatientResponse)
async def create_patient(patient_data: PatientCreate):
    db = SessionLocal()
    try:
        patient_id = f"P{uuid.uuid4().hex[:12].upper()}"
        lab_results = patient_data.labResults or {}

        db_patient = PatientModel(
            id=patient_id,
            name=patient_data.name,
            age=patient_data.age,
            gender=patient_data.gender,
            assigned_clinician=patient_data.assignedClinician,
            visit_date=patient_data.visitDate,
            medical_conditions=patient_data.medicalConditions or [],
            current_medications=patient_data.currentMedications or [],
            history=patient_data.history or [],
            total_cholesterol=lab_results.get("totalCholesterol"),
            blood_pressure=lab_results.get("bloodPressure"),
            fasting_glucose=lab_results.get("fastingGlucose"),
            triglycerides=lab_results.get("triglycerides"),
            ldl_cholesterol=lab_results.get("ldlCholesterol"),
            hdl_cholesterol=lab_results.get("hdlCholesterol"),
            hemoglobin_a1c=lab_results.get("hemoglobinA1c"),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        db.add(db_patient)
        db.commit()
        db.refresh(db_patient)

        return PatientResponse(
            id=db_patient.id,
            name=db_patient.name,
            age=db_patient.age,
            gender=db_patient.gender,
            assignedClinician=db_patient.assigned_clinician,
            visitDate=db_patient.visit_date,
            medicalConditions=db_patient.medical_conditions,
            currentMedications=db_patient.current_medications,
            history=db_patient.history,
            totalCholesterol=db_patient.total_cholesterol,
            bloodPressure=db_patient.blood_pressure,
            fastingGlucose=db_patient.fasting_glucose,
            triglycerides=db_patient.triglycerides,
            ldlCholesterol=db_patient.ldl_cholesterol,
            hdlCholesterol=db_patient.hdl_cholesterol,
            hemoglobinA1c=db_patient.hemoglobin_a1c,
            createdAt=db_patient.created_at,
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Failed to create patient: {str(e)}")
    finally:
        db.close()


@router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(patient_id: str):
    db = SessionLocal()
    try:
        db_patient = db.query(PatientModel).filter(PatientModel.id == patient_id).first()
        if not db_patient:
            raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")

        return PatientResponse(
            id=db_patient.id,
            name=db_patient.name,
            age=db_patient.age,
            gender=db_patient.gender,
            assignedClinician=db_patient.assigned_clinician,
            visitDate=db_patient.visit_date,
            medicalConditions=db_patient.medical_conditions,
            currentMedications=db_patient.current_medications,
            history=db_patient.history,
            totalCholesterol=db_patient.total_cholesterol,
            bloodPressure=db_patient.blood_pressure,
            fastingGlucose=db_patient.fasting_glucose,
            triglycerides=db_patient.triglycerides,
            ldlCholesterol=db_patient.ldl_cholesterol,
            hdlCholesterol=db_patient.hdl_cholesterol,
            hemoglobinA1c=db_patient.hemoglobin_a1c,
            createdAt=db_patient.created_at,
        )
    finally:
        db.close()


@router.get("", response_model=list[PatientResponse])
async def list_patients(skip: int = Query(0), limit: int = Query(100)):
    db = SessionLocal()
    try:
        db_patients = db.query(PatientModel).offset(skip).limit(limit).all()

        return [
            PatientResponse(
                id=p.id,
                name=p.name,
                age=p.age,
                gender=p.gender,
                assignedClinician=p.assigned_clinician,
                visitDate=p.visit_date,
                medicalConditions=p.medical_conditions,
                currentMedications=p.current_medications,
                history=p.history,
                totalCholesterol=p.total_cholesterol,
                bloodPressure=p.blood_pressure,
                fastingGlucose=p.fasting_glucose,
                triglycerides=p.triglycerides,
                ldlCholesterol=p.ldl_cholesterol,
                hdlCholesterol=p.hdl_cholesterol,
                hemoglobinA1c=p.hemoglobin_a1c,
                createdAt=p.created_at,
            )
            for p in db_patients
        ]
    finally:
        db.close()
