from flask import Blueprint, jsonify, abort
from ..database import SessionLocal
from ..models import PredictionModel

router = Blueprint('explanations', __name__, url_prefix='/explanations')


@router.route('/<prediction_id>', methods=['GET'])
def get_prediction_explanation(prediction_id: str):
    db = SessionLocal()
    prediction = db.query(PredictionModel).filter(PredictionModel.id == prediction_id).first()
    db.close()
    if not prediction:
        abort(404, description='Prediction not found')

    return jsonify({
        'predictionId': prediction.id,
        'patientId': prediction.patient_id,
        'model': prediction.model_name,
        'explanation': prediction.explanation,
        'shapValues': prediction.shap_values,
        'riskScore': prediction.risk_score,
        'riskLevel': prediction.risk_level,
        'timestamp': prediction.timestamp.isoformat() if prediction.timestamp else None
    })


@router.route('/<prediction_id>/chart', methods=['GET'])
def get_shap_chart_data(prediction_id: str):
    db = SessionLocal()
    prediction = db.query(PredictionModel).filter(PredictionModel.id == prediction_id).first()
    db.close()
    if not prediction:
        abort(404, description='Prediction not found')

    shap_values = prediction.shap_values or []
    sorted_shaps = sorted(shap_values, key=lambda x: abs(x.get('impact', 0)), reverse=True)

    return jsonify({
        'features': [sv.get('feature') for sv in sorted_shaps],
        'impacts': [sv.get('impact') for sv in sorted_shaps],
        'directions': [sv.get('direction') for sv in sorted_shaps],
        'values': [sv.get('value') for sv in sorted_shaps],
        'baselineValue': prediction.probability,
        'shapelyValue': prediction.risk_score,
        'model': prediction.model_name
    })


@router.route('/<prediction_id>/summary', methods=['GET'])
def get_prediction_summary(prediction_id: str):
    db = SessionLocal()
    prediction = db.query(PredictionModel).filter(PredictionModel.id == prediction_id).first()
    db.close()
    if not prediction:
        abort(404, description='Prediction not found')

    shap_values = prediction.shap_values or []
    positive = [sv for sv in shap_values if sv.get('direction') == 'positive']
    negative = [sv for sv in shap_values if sv.get('direction') == 'negative']

    positive.sort(key=lambda x: x.get('impact', 0), reverse=True)
    negative.sort(key=lambda x: x.get('impact', 0), reverse=True)

    return jsonify({
        'prediction': {
            'riskScore': prediction.risk_score,
            'riskLevel': prediction.risk_level,
            'probability': prediction.probability,
            'confidence': prediction.confidence,
            'model': prediction.model_name
        },
        'topIncreasingFactors': positive[:3],
        'topDecreasingFactors': negative[:3],
        'explanation': prediction.explanation
    })
