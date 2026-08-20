from flask import Blueprint, request, jsonify, abort
from datetime import datetime
import uuid
from ..database import SessionLocal
from ..models import PatientModel

router = Blueprint('patients', __name__, url_prefix='/patients')


@router.route('', methods=['POST'])
def create_patient():
    payload = request.get_json() or {}
    db = SessionLocal()
    try:
        patient_id = f"P{uuid.uuid4().hex[:12].upper()}"
        lab = payload.get('labResults', {})

        db_patient = PatientModel(
            id=patient_id,
            name=payload.get('name'),
            age=payload.get('age'),
            gender=payload.get('gender'),
            assigned_clinician=payload.get('assignedClinician'),
            visit_date=payload.get('visitDate'),
            medical_conditions=payload.get('medicalConditions', []),
            current_medications=payload.get('currentMedications', []),
            history=payload.get('history', []),
            total_cholesterol=lab.get('totalCholesterol'),
            blood_pressure=lab.get('bloodPressure'),
            fasting_glucose=lab.get('fastingGlucose'),
            triglycerides=lab.get('triglycerides'),
            ldl_cholesterol=lab.get('ldlCholesterol'),
            hdl_cholesterol=lab.get('hdlCholesterol'),
            hemoglobin_a1c=lab.get('hemoglobinA1c'),
            created_at=datetime.utcnow()
        )

        db.add(db_patient)
        db.commit()
        db.refresh(db_patient)

        return jsonify({
            'id': db_patient.id,
            'name': db_patient.name,
            'age': db_patient.age,
            'gender': db_patient.gender,
            'assignedClinician': db_patient.assigned_clinician,
            'visitDate': db_patient.visit_date,
            'medicalConditions': db_patient.medical_conditions,
            'currentMedications': db_patient.current_medications,
            'history': db_patient.history or [],
            'labResults': {
                'totalCholesterol': db_patient.total_cholesterol,
                'bloodPressure': db_patient.blood_pressure,
                'fastingGlucose': db_patient.fasting_glucose,
                'triglycerides': db_patient.triglycerides,
                'ldlCholesterol': db_patient.ldl_cholesterol,
                'hdlCholesterol': db_patient.hdl_cholesterol,
                'hemoglobinA1c': db_patient.hemoglobin_a1c,
            },
            'createdAt': db_patient.created_at.isoformat() if db_patient.created_at else None
        })
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db.close()


@router.route('/<patient_id>', methods=['GET'])
def get_patient(patient_id: str):
    db = SessionLocal()
    db_patient = db.query(PatientModel).filter(PatientModel.id == patient_id).first()
    if not db_patient:
        db.close()
        abort(404, description='Patient not found')

    result = {
        'id': db_patient.id,
        'name': db_patient.name,
        'age': db_patient.age,
        'gender': db_patient.gender,
        'assignedClinician': db_patient.assigned_clinician,
        'visitDate': db_patient.visit_date,
        'medicalConditions': db_patient.medical_conditions,
        'currentMedications': db_patient.current_medications,
        'labResults': {
            'totalCholesterol': db_patient.total_cholesterol,
            'bloodPressure': db_patient.blood_pressure,
            'fastingGlucose': db_patient.fasting_glucose,
            'triglycerides': db_patient.triglycerides,
            'ldlCholesterol': db_patient.ldl_cholesterol,
            'hdlCholesterol': db_patient.hdl_cholesterol,
            'hemoglobinA1c': db_patient.hemoglobin_a1c,
        },
        'createdAt': db_patient.created_at.isoformat() if db_patient.created_at else None
    }
    db.close()
    return jsonify(result)


@router.route('/<patient_id>', methods=['PUT'])
def update_patient(patient_id: str):
    payload = request.get_json() or {}
    db = SessionLocal()
    db_patient = db.query(PatientModel).filter(PatientModel.id == patient_id).first()
    if not db_patient:
        db.close()
        abort(404, description='Patient not found')

    # Update fields if provided
    if 'name' in payload:
        db_patient.name = payload.get('name')
    if 'age' in payload:
        db_patient.age = payload.get('age')
    if 'gender' in payload:
        db_patient.gender = payload.get('gender')
    if 'assignedClinician' in payload:
        db_patient.assigned_clinician = payload.get('assignedClinician')
    if 'visitDate' in payload:
        db_patient.visit_date = payload.get('visitDate')
    if 'medicalConditions' in payload:
        db_patient.medical_conditions = payload.get('medicalConditions')
    if 'currentMedications' in payload:
        db_patient.current_medications = payload.get('currentMedications')
    if 'history' in payload:
        db_patient.history = payload.get('history')

    if 'labResults' in payload:
        lab = payload.get('labResults', {})
        db_patient.total_cholesterol = lab.get('totalCholesterol')
        db_patient.blood_pressure = lab.get('bloodPressure')
        db_patient.fasting_glucose = lab.get('fastingGlucose')
        db_patient.triglycerides = lab.get('triglycerides')
        db_patient.ldl_cholesterol = lab.get('ldlCholesterol')
        db_patient.hdl_cholesterol = lab.get('hdlCholesterol')
        db_patient.hemoglobin_a1c = lab.get('hemoglobinA1c')

    db_patient.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_patient)
    updated = {
        'id': db_patient.id,
        'name': db_patient.name,
        'age': db_patient.age,
        'gender': db_patient.gender,
        'assignedClinician': db_patient.assigned_clinician,
        'visitDate': db_patient.visit_date,
        'medicalConditions': db_patient.medical_conditions,
        'currentMedications': db_patient.current_medications,
        'labResults': {
            'totalCholesterol': db_patient.total_cholesterol,
            'bloodPressure': db_patient.blood_pressure,
            'fastingGlucose': db_patient.fasting_glucose,
            'triglycerides': db_patient.triglycerides,
            'ldlCholesterol': db_patient.ldl_cholesterol,
            'hdlCholesterol': db_patient.hdl_cholesterol,
            'hemoglobinA1c': db_patient.hemoglobin_a1c,
        },
        'createdAt': db_patient.created_at.isoformat() if db_patient.created_at else None
    }
    db.close()
    return jsonify(updated)


@router.route('', methods=['GET'])
def list_patients():
    skip = int(request.args.get('skip', 0))
    limit = int(request.args.get('limit', 100))
    db = SessionLocal()
    patients = db.query(PatientModel).offset(skip).limit(limit).all()

    response = [
        {
            'id': p.id,
            'name': p.name,
            'age': p.age,
            'gender': p.gender,
            'assignedClinician': p.assigned_clinician,
            'visitDate': p.visit_date,
            'medicalConditions': p.medical_conditions,
            'currentMedications': p.current_medications,
            'history': p.history or [],
            'labResults': {
                'totalCholesterol': p.total_cholesterol,
                'bloodPressure': p.blood_pressure,
                'fastingGlucose': p.fasting_glucose,
                'triglycerides': p.triglycerides,
                'ldlCholesterol': p.ldl_cholesterol,
                'hdlCholesterol': p.hdl_cholesterol,
                'hemoglobinA1c': p.hemoglobin_a1c,
            },
            'createdAt': p.created_at.isoformat() if p.created_at else None
        }
        for p in patients
    ]
    db.close()
    return jsonify(response)
