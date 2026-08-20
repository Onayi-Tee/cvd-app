from flask import Blueprint, request, jsonify, send_file, abort, Response
from sqlalchemy.orm import Session
from datetime import datetime
import uuid
import json
import csv
import io

from ..database import SessionLocal
from ..models import PredictionRecordModel, PredictionModel

router = Blueprint('records', __name__, url_prefix='/records')


@router.route('/predictions', methods=['POST'])
def save_prediction_record():
    record = request.get_json() or {}
    db = SessionLocal()
    try:
        db_record = PredictionRecordModel(
            id=f"REC{uuid.uuid4().hex[:12].upper()}",
            patient_id=record.get('patientId'),
            patient_name=record.get('patientName'),
            prediction_id=record.get('prediction', {}).get('id'),
            timestamp=datetime.utcnow(),
            notes=record.get('notes')
        )

        db.add(db_record)
        db.commit()
        db.refresh(db_record)

        return jsonify({
            'success': True,
            'message': 'Prediction record saved successfully',
            'recordId': db_record.id
        })
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db.close()


@router.route('/predictions', methods=['GET'])
def get_prediction_records():
    skip = int(request.args.get('skip', 0))
    limit = int(request.args.get('limit', 100))
    db = SessionLocal()
    try:
        records = db.query(PredictionRecordModel).order_by(PredictionRecordModel.timestamp.desc()).offset(skip).limit(limit).all()
        result = []
        for record in records:
            prediction = db.query(PredictionModel).filter(PredictionModel.id == record.prediction_id).first()
            pred_obj = None
            if prediction:
                pred_obj = {
                    'id': prediction.id,
                    'patientId': prediction.patient_id,
                    'riskScore': prediction.risk_score,
                    'riskLevel': prediction.risk_level,
                    'probability': prediction.probability,
                    'confidence': prediction.confidence,
                    'model': prediction.model_name,
                    'timestamp': prediction.timestamp.isoformat() if prediction.timestamp else None,
                    'shapValues': [sv for sv in (prediction.shap_values or [])],
                    'explanation': prediction.explanation or ''
                }

            result.append({
                'id': record.id,
                'patientId': record.patient_id,
                'patientName': record.patient_name,
                'prediction': pred_obj,
                'timestamp': record.timestamp.isoformat() if record.timestamp else None,
                'notes': record.notes
            })

        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 400
    finally:
        db.close()


@router.route('/export', methods=['GET'])
def export_predictions():
    fmt = request.args.get('format', 'json')
    db = SessionLocal()
    try:
        records = db.query(PredictionRecordModel).all()

        if fmt == 'json':
            data = []
            for record in records:
                prediction = db.query(PredictionModel).filter(PredictionModel.id == record.prediction_id).first()
                if prediction:
                    data.append({
                        'recordId': record.id,
                        'patientId': record.patient_id,
                        'patientName': record.patient_name,
                        'predictionId': prediction.id,
                        'riskScore': prediction.risk_score,
                        'riskLevel': prediction.risk_level,
                        'probability': prediction.probability,
                        'confidence': prediction.confidence,
                        'model': prediction.model_name,
                        'timestamp': prediction.timestamp.isoformat() if prediction.timestamp else None,
                        'notes': record.notes
                    })

            json_str = json.dumps(data, indent=2)
            return Response(json_str, mimetype='application/json', headers={"Content-Disposition": "attachment; filename=predictions.json"})

        elif fmt == 'csv':
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                'Record ID', 'Patient ID', 'Patient Name', 'Prediction ID',
                'Risk Score', 'Risk Level', 'Probability', 'Confidence',
                'Model', 'Timestamp', 'Notes'
            ])

            for record in records:
                prediction = db.query(PredictionModel).filter(PredictionModel.id == record.prediction_id).first()
                if prediction:
                    writer.writerow([
                        record.id,
                        record.patient_id,
                        record.patient_name,
                        prediction.id,
                        prediction.risk_score,
                        prediction.risk_level,
                        prediction.probability,
                        prediction.confidence,
                        prediction.model_name,
                        prediction.timestamp.isoformat() if prediction.timestamp else None,
                        record.notes or ''
                    ])

            csv_str = output.getvalue()
            return Response(csv_str, mimetype='text/csv', headers={"Content-Disposition": "attachment; filename=predictions.csv"})

        else:
            return jsonify({'error': 'Unsupported export format'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 400
    finally:
        db.close()
