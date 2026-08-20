from flask import Blueprint, request, jsonify, abort
from datetime import datetime
import uuid

from ..database import SessionLocal
from ..models import PatientModel, PredictionModel
from ..ml_service import ml_service

router = Blueprint('predictions', __name__, url_prefix='/predictions')


def create_prediction_record(model_name: str, prediction_data: dict, patient_id: str, db):
    prediction_id = f"PRED{uuid.uuid4().hex[:12].upper()}"
    risk_score = float(prediction_data.get('risk_score', 0.0))
    risk_level = str(prediction_data.get('risk_level', 'Unknown'))
    probability = float(prediction_data.get('probability', 0.0))
    confidence = float(prediction_data.get('confidence', 0.0))
    shap_values_raw = prediction_data.get('shap_values', []) or []
    explanation = str(prediction_data.get('explanation', ''))

    db_prediction = PredictionModel(
        id=prediction_id,
        patient_id=patient_id,
        risk_score=risk_score,
        risk_level=risk_level,
        probability=probability,
        confidence=confidence,
        model_name=model_name,
        shap_values=shap_values_raw,
        explanation=explanation,
        timestamp=datetime.utcnow()
    )

    db.add(db_prediction)
    db.commit()
    db.refresh(db_prediction)

    return {
        'id': db_prediction.id,
        'patientId': db_prediction.patient_id,
        'riskScore': db_prediction.risk_score,
        'riskLevel': db_prediction.risk_level,
        'probability': db_prediction.probability,
        'confidence': db_prediction.confidence,
        'model': model_name,
        'timestamp': db_prediction.timestamp.isoformat() if db_prediction.timestamp is not None else None,
        'shapValues': [sv for sv in (db_prediction.shap_values or [])],
        'explanation': db_prediction.explanation or ''
    }


def prepare_patient_data(db_patient):
    return {
        'age': db_patient.age,
        'gender': db_patient.gender,
        'gender_encoded': 0 if db_patient.gender == 'Male' else 1,
        'medicalConditions': db_patient.medical_conditions or [],
        'currentMedications': db_patient.current_medications or [],
        'history': db_patient.history if isinstance(db_patient.history, list) else [],
        'labResults': {
            'totalCholesterol': db_patient.total_cholesterol,
            'bloodPressure': db_patient.blood_pressure,
            'fastingGlucose': db_patient.fasting_glucose,
            'triglycerides': db_patient.triglycerides,
            'ldlCholesterol': db_patient.ldl_cholesterol,
            'hdlCholesterol': db_patient.hdl_cholesterol,
            'hemoglobinA1c': db_patient.hemoglobin_a1c,
        }
    }


@router.route('/behrt', methods=['POST'])
def predict_behrt():
    payload = request.get_json() or {}
    db = SessionLocal()
    patient_id = payload.get('patientId')
    if not patient_id:
        db.close()
        abort(400, description='patientId is required')

    db_patient = db.query(PatientModel).filter(PatientModel.id == str(patient_id)).first()
    if not db_patient:
        db.close()
        abort(404, description='Patient not found')

    try:
        patient_data = prepare_patient_data(db_patient)
        prediction_data = ml_service.predict_behrt(patient_data) or {}
        result = create_prediction_record('BEHRT', prediction_data, str(patient_id), db)
        return jsonify(result)
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db.close()


@router.route('/rnn', methods=['POST'])
def predict_rnn():
    payload = request.get_json() or {}
    db = SessionLocal()
    patient_id = payload.get('patientId')
    if not patient_id:
        db.close()
        abort(400, description='patientId is required')

    db_patient = db.query(PatientModel).filter(PatientModel.id == str(patient_id)).first()
    if not db_patient:
        db.close()
        abort(404, description='Patient not found')

    try:
        patient_data = prepare_patient_data(db_patient)
        prediction_data = ml_service.predict_rnn(patient_data) or {}
        result = create_prediction_record('RNN', prediction_data, str(patient_id), db)
        return jsonify(result)
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db.close()


@router.route('/lstm', methods=['POST'])
def predict_lstm():
    payload = request.get_json() or {}
    db = SessionLocal()
    patient_id = payload.get('patientId')
    if not patient_id:
        db.close()
        abort(400, description='patientId is required')

    db_patient = db.query(PatientModel).filter(PatientModel.id == str(patient_id)).first()
    if not db_patient:
        db.close()
        abort(404, description='Patient not found')

    try:
        patient_data = prepare_patient_data(db_patient)
        prediction_data = ml_service.predict_lstm(patient_data) or {}
        result = create_prediction_record('LSTM', prediction_data, str(patient_id), db)
        return jsonify(result)
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db.close()


@router.route('/logistic', methods=['POST'])
def predict_logistic():
    payload = request.get_json() or {}
    db = SessionLocal()
    patient_id = payload.get('patientId')
    if not patient_id:
        db.close()
        abort(400, description='patientId is required')

    db_patient = db.query(PatientModel).filter(PatientModel.id == str(patient_id)).first()
    if not db_patient:
        db.close()
        abort(404, description='Patient not found')

    try:
        patient_data = prepare_patient_data(db_patient)
        prediction_data = ml_service.predict_logistic_regression(patient_data) or {}
        result = create_prediction_record('LogisticRegression', prediction_data, str(patient_id), db)
        return jsonify(result)
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db.close()


@router.route('/<patient_id>/history', methods=['GET'])
def get_prediction_history(patient_id: str):
    db = SessionLocal()
    predictions = db.query(PredictionModel).filter(PredictionModel.patient_id == patient_id).order_by(PredictionModel.timestamp.desc()).all()
    response = [
        {
            'id': p.id,
            'patientId': p.patient_id,
            'riskScore': p.risk_score,
            'riskLevel': p.risk_level,
            'probability': p.probability,
            'confidence': p.confidence,
            'model': p.model_name,
            'timestamp': p.timestamp.isoformat() if p.timestamp is not None else None,
            'shapValues': [sv for sv in (p.shap_values or [])],
            'explanation': p.explanation or ''
        }
        for p in predictions
    ]
    db.close()
    return jsonify(response)


@router.route('', methods=['GET'])
def get_all_predictions():
    skip = int(request.args.get('skip', 0))
    limit = int(request.args.get('limit', 100))
    db = SessionLocal()
    predictions = db.query(PredictionModel).order_by(PredictionModel.timestamp.desc()).offset(skip).limit(limit).all()

    response = [
        {
            'id': p.id,
            'patientId': p.patient_id,
            'riskScore': p.risk_score,
            'riskLevel': p.risk_level,
            'probability': p.probability,
            'confidence': p.confidence,
            'model': p.model_name,
            'timestamp': p.timestamp.isoformat() if p.timestamp is not None else None,
            'shapValues': [sv for sv in (p.shap_values or [])],
            'explanation': p.explanation or ''
        }
        for p in predictions
    ]
    db.close()
    return jsonify(response)