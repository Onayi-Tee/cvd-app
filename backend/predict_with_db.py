"""
Prediction endpoint with MySQL database integration
Accepts patient_code and clinician_id, retrieves clinical data, and runs B-EHRT predictions
"""

import logging
import pickle
import uuid
import base64
import io
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Union

import numpy as np
import torch
import matplotlib.pyplot as plt
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from .config import settings
from .db_models import PatientService
from .database import SessionLocal
from sqlalchemy import text
from .db_models import Patient as DBPatient, Prediction as DBPrediction
from .db_models import User as DBUser
from .shap_explainer import SHAPExplainer
from .report_generator import generate_clinical_report_base64

logger = logging.getLogger(__name__)

router = APIRouter()

# Model classes
CLASS_NAMES = ["no_failure", "at_risk", "heart_failure"]
MAX_SEQUENCE_LENGTH = 128

# Load vocabulary
VOCAB: Dict[str, int] = {}
VOCAB_PATH = Path(settings.VOCAB_PATH)
if VOCAB_PATH.exists():
    try:
        with open(VOCAB_PATH, "rb") as vocab_file:
            VOCAB = pickle.load(vocab_file)
        logger.info(f"Loaded vocabulary with {len(VOCAB)} tokens")
    except Exception as e:
        logger.warning(f"Could not load vocabulary: {e}")
        VOCAB = {}


# ==================== Request/Response Models ====================

class PredictPatientRequest(BaseModel):
    """Request model for patient-based prediction"""
    patient_code: str = Field(..., description="Patient code (e.g., PAT-0001)")
    clinician_id: int = Field(..., description="Clinician ID requesting the prediction")
    save_to_db: bool = Field(True, description="Whether to save prediction to database")
    save_plots: bool = Field(False, description="Whether to save SHAP plots")
    top_k: int = Field(10, description="Number of top SHAP contributions to return")


class RiskScore(BaseModel):
    """Risk probability for a specific condition"""
    condition: str = Field(..., description="Condition name (e.g., 'Heart Failure')")
    probability: float = Field(..., ge=0, le=1, description="Risk probability 0-1")
    risk_level: str = Field(..., description="Risk level: Low/Medium/High/Critical")


class PredictPatientResponse(BaseModel):
    """Response model for patient predictions"""
    prediction_id: str = Field(..., description="Unique prediction ID")
    patient_code: str = Field(..., description="Patient code")
    patient_id: str = Field(..., description="Patient ID in database (int or PAT-xxxx string)")
    model_name: str = Field(..., description="Model used (BEHRT)")
    timestamp: str = Field(..., description="Prediction timestamp")
    
    # Risk scores
    risk_scores: List[RiskScore] = Field(..., description="Risk probabilities for conditions")
    overall_risk_score: float = Field(..., ge=0, le=1, description="Overall risk 0-1")
    overall_risk_level: str = Field(..., description="Overall risk level")
    confidence: float = Field(..., ge=0, le=1, description="Confidence in prediction")
    
    # Explainability
    shap_values: List[Dict] = Field(..., description="Top SHAP feature contributions")
    explanation: str = Field(..., description="Human-readable explanation")
    shap_summary_plot_base64: Optional[str] = Field(None, description="SHAP summary plot as base64")
    shap_force_plot_base64: Optional[str] = Field(None, description="SHAP force plot as base64 (interactive HTML)")
    
    # Metadata
    clinical_data_used: Dict = Field(..., description="Clinical data used for prediction")
    saved_to_db: bool = Field(..., description="Whether prediction was saved to database")


# ==================== Tokenization & Preprocessing ====================

def _normalize_token(token) -> int:
    """Convert token to vocabulary ID.

    Try several normalized variants for ICD-like codes so that entries like
    'I50.1' or 'i50.1' match vocabulary keys (with/without dot or uppercased).
    """
    if isinstance(token, int):
        return token

    if isinstance(token, str):
        t = token.strip()
        if t.isdigit():
            return int(t)

        candidates = [
            t,
            t.upper(),
            t.replace('.', ''),
            t.replace('.', '').upper(),
            t.split('.')[0],
            t.split('.')[0].upper(),
        ]

        for cand in candidates:
            if cand in VOCAB:
                try:
                    return int(VOCAB[cand])
                except Exception:
                    continue

        if ':' in t and t in VOCAB:
            return int(VOCAB[t])

    return 0


def _tokenize_clinical_sequence(history: List) -> List[int]:
    """Convert clinical history to token IDs"""
    if not history:
        return [0] * MAX_SEQUENCE_LENGTH
    
    tokens = [_normalize_token(item) for item in history[:MAX_SEQUENCE_LENGTH]]
    # Pad to max length
    tokens = tokens + [0] * max(0, MAX_SEQUENCE_LENGTH - len(tokens))
    return tokens[:MAX_SEQUENCE_LENGTH]


def _build_clinical_sequence(patient: DBPatient) -> List:
    """
    Build clinical sequence from patient data
    Combines medical conditions, medications, and lab results into token sequence
    """
    sequence = []
    
    # Add medical conditions
    if patient.medical_record_number:
        sequence.append(f"MRN:{patient.medical_record_number}")
    
    # Add gender as a token
    if patient.gender:
        sequence.append(f"GENDER:{patient.gender}")
    
    # Add age group as a token
    age = patient.get_age()
    age_group = f"AGE:{age // 10 * 10}-{age // 10 * 10 + 9}"
    sequence.append(age_group)
    
    return sequence


def _prepare_behrt_input(patient: DBPatient) -> Dict:
    """
    Prepare tokenized input for B-EHRT model
    Returns input IDs and feature names for explainability
    """
    # Build clinical sequence
    clinical_sequence = _build_clinical_sequence(patient)
    
    # Tokenize
    token_ids = _tokenize_clinical_sequence(clinical_sequence)
    
    # Create feature names for SHAP (simple, deterministic tokens)
    feature_names = []
    for i in range(MAX_SEQUENCE_LENGTH):
        if i < len(clinical_sequence):
            feature_names.append(str(clinical_sequence[i]))
        else:
            feature_names.append(f"padding_{i}")
    
    return {
        "input_ids": np.array(token_ids, dtype=np.int32),
        "feature_names": feature_names,
        "clinical_sequence": clinical_sequence,
    }


# ==================== SHAP Plot Generation ====================

def _generate_shap_summary_plot_base64(
    explainer: SHAPExplainer,
    explanation,
    feature_names: List[str],
    class_index: int
) -> Optional[str]:
    """
    Generate SHAP summary plot and return as base64 encoded PNG
    """
    try:
        shap_values = explainer._extract_shap_values(explanation, class_index)
        shap_values = np.asarray(shap_values)
        if shap_values.ndim == 1:
            shap_values = shap_values[np.newaxis, :]

        # Create figure
        plt.figure(figsize=(10, 6))
        import shap
        shap.summary_plot(shap_values, features=np.array(feature_names), show=False)
        plt.tight_layout()

        # Convert to base64
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
        buffer.seek(0)
        plt.close()

        image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        logger.info("Generated SHAP summary plot as base64")
        return image_base64

    except Exception as e:
        logger.warning(f"Could not generate SHAP summary plot: {e}")
        return None


def _generate_shap_force_plot_base64(
    explainer: SHAPExplainer,
    explanation,
    feature_names: List[str],
    class_index: int
) -> Optional[str]:
    """
    Generate SHAP force plot and return as base64 encoded HTML
    """
    try:
        import shap
        base_values = explanation.base_values
        if isinstance(base_values, list):
            base_value = base_values[class_index][0]
        else:
            base_values = np.asarray(base_values)
            base_value = base_values[0, class_index] if base_values.ndim == 2 else base_values[class_index]

        shap_values = explainer._extract_shap_values(explanation, class_index)
        shap_values = np.asarray(shap_values)
        if shap_values.ndim == 1:
            shap_values = shap_values[np.newaxis, :]

        # Create force plot (returns HTML)
        force_plot = shap.force_plot(
            base_value,
            shap_values,
            feature_names=feature_names,
            matplotlib=False
        )

        # Get HTML string
        html_str = force_plot.data if hasattr(force_plot, 'data') else str(force_plot)
        html_base64 = base64.b64encode(html_str.encode('utf-8')).decode('utf-8')

        logger.info("Generated SHAP force plot as base64")
        return html_base64

    except Exception as e:
        logger.warning(f"Could not generate SHAP force plot: {e}")
        return None

def _map_probability_to_risk_level(probability: float) -> str:
    """Map probability to risk level"""
    if probability < 0.33:
        return "Low"
    elif probability < 0.67:
        return "Medium"
    elif probability < 0.85:
        return "High"
    else:
        return "Critical"


# ==================== Main Prediction Endpoint ====================

@router.post("/predict-patient", response_model=PredictPatientResponse)
async def predict_patient(request: Request, payload: PredictPatientRequest):
    """
    Predict CVD risk for a patient using their clinical data from database
    
    Args:
        patient_code: Patient code (PAT-XXXX format)
        clinician_id: Clinician requesting prediction (for audit)
        save_to_db: Whether to store prediction in database
        save_plots: Whether to generate and save SHAP plots
        top_k: Number of top SHAP contributions to return
    
    Returns:
        Prediction with risk scores, explainability, and metadata
    """
    
    logger.info(f"Prediction request for patient_code={payload.patient_code}, "
                f"clinician_id={payload.clinician_id}")
    
    # ==================== 1. Validate Clinician ====================
    
    db_session = SessionLocal()
    try:
        clinician = db_session.query(DBUser).filter(
            DBUser.id == payload.clinician_id
        ).first()
        
        if not clinician or not clinician.is_active:
            raise HTTPException(
                status_code=403,
                detail=f"Clinician ID {payload.clinician_id} is invalid or inactive"
            )
        
        logger.info(f"Clinician validated: {clinician.username}")
        
        # ==================== 2. Fetch Patient from Database ====================
        
        # Try to lookup by `patient_code` (newer schema). If the underlying
        # `patients` table doesn't have that column (older schema), fall back
        # to a raw query by `id` or `name` and build a minimal patient object.
        try:
            patient = db_session.query(DBPatient).filter(
                DBPatient.patient_code == payload.patient_code,
                DBPatient.is_active == True
            ).first()
        except Exception as e:
            logger.warning(f"Patient lookup by patient_code failed, trying fallback: {e}")
            row = db_session.execute(
                text("SELECT * FROM patients WHERE id = :code OR name = :code LIMIT 1"),
                {"code": payload.patient_code}
            ).first()
            if not row:
                raise HTTPException(status_code=404, detail=f"Patient with code '{payload.patient_code}' not found")

            # SQLAlchemy Row -> mapping
            mapping = dict(row._mapping)

            class _SimplePatient:
                def __init__(self, mapping):
                    self.id = mapping.get('id')
                    self.name = mapping.get('name')
                    self.gender = mapping.get('gender')
                    self.date_of_birth = mapping.get('date_of_birth')
                    self.medical_record_number = mapping.get('medical_record_number') if 'medical_record_number' in mapping else None
                    self.patient_code = mapping.get('patient_code') if 'patient_code' in mapping else str(self.id)

                def get_age(self):
                    try:
                        from datetime import date
                        if self.date_of_birth:
                            dob = self.date_of_birth
                            if isinstance(dob, str):
                                dob = date.fromisoformat(dob)
                            today = date.today()
                            return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
                    except Exception:
                        pass
                    return 60

            patient = _SimplePatient(mapping)

        if not patient:
            raise HTTPException(
                status_code=404,
                detail=f"Patient with code '{payload.patient_code}' not found"
            )
        
        logger.info(f"Patient found: {patient.name} (ID={patient.id})")
        
        # Optional: Verify clinician has access to patient
        # (In your system, any clinician might be able to access any patient,
        #  or you might implement department-based access control)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Database error during validation: {e}")
        raise HTTPException(status_code=500, detail="Database error during validation")
    
    # ==================== 3. Prepare B-EHRT Input ====================
    
    try:
        input_data = _prepare_behrt_input(patient)
        input_ids = input_data["input_ids"]
        feature_names = input_data["feature_names"]
        clinical_sequence = input_data["clinical_sequence"]
        logger.info(f"Prepared B-EHRT input: {len(clinical_sequence)} clinical tokens")
    except Exception as e:
        logger.error(f"Error preparing B-EHRT input: {e}")
        raise HTTPException(status_code=500, detail="Error preparing prediction input")
    
    # ==================== 4. Run B-EHRT Model ====================
    
    app_state = request.app.state
    model = getattr(app_state, "behrt_model", None)
    explainer = getattr(app_state, "shap_explainer", None)
    
    if model is None:
        raise HTTPException(status_code=503, detail="B-EHRT model not loaded")
    
    # Initialize SHAP explainer on first prediction
    if explainer is None:
        logger.info("Initializing SHAP explainer...")
        try:
            explainer = SHAPExplainer(
                model=model,
                max_sequence_length=MAX_SEQUENCE_LENGTH,
                class_names=CLASS_NAMES,
                device="cpu",
            )
            app_state.shap_explainer = explainer
            logger.info("SHAP explainer initialized")
        except Exception as e:
            logger.warning(f"Could not initialize SHAP explainer: {e}")
    
    try:
        # Get prediction probabilities
        with torch.no_grad():
            logits = model(torch.from_numpy(np.array([input_ids])))
            probabilities = torch.softmax(logits, dim=1)[0].cpu().numpy().tolist()
        
        logger.info(f"Model output probabilities: {probabilities}")
        
        if len(probabilities) != len(CLASS_NAMES):
            raise ValueError(f"Expected {len(CLASS_NAMES)} probabilities, got {len(probabilities)}")
        
    except Exception as e:
        logger.error(f"Error running B-EHRT model: {e}")
        raise HTTPException(status_code=500, detail="Error running prediction model")
    
    # ==================== 5. Extract Risk Scores ====================
    
    predicted_index = int(np.argmax(probabilities))
    predicted_class = CLASS_NAMES[predicted_index]
    
    # Create risk scores for each condition
    risk_scores = []
    for i, class_name in enumerate(CLASS_NAMES):
        prob = float(probabilities[i])
        risk_level = _map_probability_to_risk_level(prob)
        
        # Map class names to conditions
        condition_name = {
            "no_failure": "Heart Failure",
            "at_risk": "Ischemic Heart Disease",
            "heart_failure": "Heart Failure (Severe)"
        }.get(class_name, class_name)
        
        risk_scores.append({
            "condition": condition_name,
            "probability": prob,
            "risk_level": risk_level
        })
    
    # Overall risk (use maximum probability across conditions)
    overall_risk_score = float(max(probabilities))
    overall_risk_level = _map_probability_to_risk_level(overall_risk_score)
    confidence = float(max(probabilities))
    
    logger.info(f"Risk scores calculated: overall={overall_risk_score:.3f}, level={overall_risk_level}")
    
    # ==================== 6. Generate Explanations (SHAP) ====================
    
    shap_values = []
    shap_summary_plot_base64 = None
    shap_force_plot_base64 = None
    explanation_text = f"B-EHRT model prediction for {patient.name}. "
    
    try:
        if explainer:
            explanation = explainer.explain(input_ids)
            top_contributions = explainer.get_top_contributions(
                explanation=explanation,
                feature_names=feature_names,
                class_index=predicted_index,
                top_k=payload.top_k,
            )
            shap_values = top_contributions
            
            explanation_text += (
                f"Predicted class: {predicted_class}. "
                f"Class probabilities: {', '.join([f'{name}={prob:.2%}' for name, prob in zip(CLASS_NAMES, probabilities)])}. "
                f"Top contributing features: {', '.join([c.get('feature', 'unknown') for c in top_contributions[:3]])}."
            )
            
            # Generate SHAP plots as base64
            shap_summary_plot_base64 = _generate_shap_summary_plot_base64(
                explainer, explanation, feature_names, predicted_index
            )
            shap_force_plot_base64 = _generate_shap_force_plot_base64(
                explainer, explanation, feature_names, predicted_index
            )
            
            logger.info("SHAP explanations generated with plots")
        else:
            explanation_text += (
                f"Predicted class: {predicted_class}. "
                f"Class probabilities: {', '.join([f'{name}={prob:.2%}' for name, prob in zip(CLASS_NAMES, probabilities)])}. "
                f"(SHAP explainer not available for detailed feature importance)"
            )
    except Exception as e:
        logger.warning(f"Error generating SHAP explanations: {e}")
        explanation_text += f"(Explainability generation error: {str(e)})"
    
    # ==================== 7. Save Prediction to Database (Optional) ====================
    
    prediction_saved = False
    try:
        if payload.save_to_db:
            prediction = DBPrediction(
                id=str(uuid.uuid4()),
                patient_id=patient.id,
                risk_score=overall_risk_score,
                risk_level=overall_risk_level,
                probability=overall_risk_score,
                heart_failure_probability=probabilities[2] if len(probabilities) > 2 else 0.0,
                ihd_probability=probabilities[1] if len(probabilities) > 1 else 0.0,
                confidence=confidence,
                model_name="BEHRT",
                timestamp=datetime.utcnow(),
                shap_values={
                    "top_contributions": shap_values,
                    "shap_summary_plot_base64": shap_summary_plot_base64,
                    "shap_force_plot_base64": shap_force_plot_base64,
                },
                explanation=explanation_text,
                created_at=datetime.utcnow()
            )
            db_session.add(prediction)
            db_session.commit()
            prediction_saved = True
            logger.info(f"Prediction saved to database with ID {prediction.id}")
    except Exception as e:
        logger.error(f"Error saving prediction to database: {e}")
        db_session.rollback()
        # Don't fail the request if DB save fails
    finally:
        db_session.close()
    
    # ==================== 8. Build Response ====================
    
    prediction_id = f"PRED-{patient.patient_code}-{uuid.uuid4().hex[:8].upper()}"
    
    response = PredictPatientResponse(
        prediction_id=prediction_id,
        patient_code=patient.patient_code,
        patient_id=patient.id,
        model_name="BEHRT",
        timestamp=datetime.utcnow().isoformat() + "Z",
        risk_scores=risk_scores,
        overall_risk_score=overall_risk_score,
        overall_risk_level=overall_risk_level,
        confidence=confidence,
        shap_values=shap_values,
        explanation=explanation_text,
        shap_summary_plot_base64=shap_summary_plot_base64,
        shap_force_plot_base64=shap_force_plot_base64,
        clinical_data_used={
            "patient_code": patient.patient_code,
            "age": patient.get_age(),
            "gender": patient.gender,
            "clinical_sequence_length": len(clinical_sequence),
        },
        saved_to_db=prediction_saved,
    )
    
    logger.info(f"Prediction completed: {prediction_id}")
    return response


@router.get("/patient-predictions/{patient_code}")
async def get_patient_predictions(patient_code: str, clinician_id: int, limit: int = 10):
    """
    Retrieve prediction history for a patient
    
    Args:
        patient_code: Patient code (PAT-XXXX)
        clinician_id: Clinician requesting (for audit)
        limit: Maximum predictions to return
    
    Returns:
        List of recent predictions for the patient
    """
    
    db_session = SessionLocal()
    try:
        patient = db_session.query(DBPatient).filter(
            DBPatient.patient_code == patient_code
        ).first()
        
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        predictions = db_session.query(DBPrediction).filter(
            DBPrediction.patient_id == patient.id
        ).order_by(DBPrediction.created_at.desc()).limit(limit).all()
        
        results = [
            {
                "id": pred.id,
                "risk_score": pred.risk_score,
                "risk_level": pred.risk_level,
                "confidence": pred.confidence,
                "heart_failure_probability": pred.heart_failure_probability,
                "ihd_probability": pred.ihd_probability,
                "timestamp": pred.created_at.isoformat(),
                "explanation": pred.explanation,
            }
            for pred in predictions
        ]
        
        return {
            "patient_code": patient_code,
            "prediction_count": len(results),
            "predictions": results
        }
    
    finally:
        db_session.close()


# ==================== Health Check ====================

@router.get("/predict/health")
async def predict_health():
    """Health check for prediction service"""
    return {
        "status": "healthy",
        "service": "B-EHRT Prediction with Database Integration",
        "version": "1.0.0",
        "endpoints": {
            "predict_patient": "POST /api/predict-patient",
            "patient_predictions": "GET /api/patient-predictions/{patient_code}",
            "generate_report": "POST /api/generate-clinical-report",
        }
    }


# ==================== Report Generation ====================

class GenerateReportRequest(BaseModel):
    """Request model for PDF report generation"""
    prediction_id: str = Field(..., description="Prediction ID")
    patient_code: str = Field(..., description="Patient code")
    clinician_id: int = Field(..., description="Clinician ID")
    include_shap_image: bool = Field(True, description="Include SHAP visualization in report")


class GenerateReportResponse(BaseModel):
    """Response model for PDF report"""
    report_base64: str = Field(..., description="PDF report as base64")
    filename: str = Field(..., description="Suggested filename")
    size_bytes: int = Field(..., description="PDF size in bytes")
    generated_at: str = Field(..., description="Report generation timestamp")


@router.post("/generate-clinical-report", response_model=GenerateReportResponse)
async def generate_clinical_report(request: Request, payload: GenerateReportRequest):
    """
    Generate a clinical PDF report with prediction, patient info, and SHAP explanation
    
    Args:
        prediction_id: ID of prediction to include
        patient_code: Patient code
        clinician_id: Clinician requesting report (for audit)
        include_shap_image: Whether to include SHAP visualization
        
    Returns:
        PDF report as base64 string
    """
    
    logger.info(f"Report generation request for {payload.patient_code}")
    
    db_session = SessionLocal()
    try:
        # Validate clinician
        clinician = db_session.query(DBUser).filter(
            DBUser.id == payload.clinician_id
        ).first()
        
        if not clinician or not clinician.is_active:
            raise HTTPException(
                status_code=403,
                detail="Invalid or inactive clinician"
            )
        
        # Get patient
        patient = db_session.query(DBPatient).filter(
            DBPatient.patient_code == payload.patient_code
        ).first()
        
        if not patient:
            raise HTTPException(
                status_code=404,
                detail=f"Patient {payload.patient_code} not found"
            )
        
        # Get latest prediction for patient (or find specific one if prediction_id provided)
        prediction_record = db_session.query(DBPrediction).filter(
            DBPrediction.patient_id == patient.id
        ).order_by(DBPrediction.created_at.desc()).first()
        
        if not prediction_record:
            raise HTTPException(
                status_code=404,
                detail=f"No predictions found for patient {payload.patient_code}"
            )
        
        # Prepare data for report
        patient_data = {
            'patient_code': patient.patient_code,
            'name': patient.name,
            'date_of_birth': patient.date_of_birth.isoformat() if patient.date_of_birth else 'N/A',
            'age': patient.get_age(),
            'gender': patient.gender,
            'mrn': patient.medical_record_number or 'N/A',
        }
        
        prediction_data = {
            'prediction_id': payload.prediction_id,
            'model_name': 'BEHRT',
            'overall_risk_score': prediction_record.risk_score,
            'overall_risk_level': prediction_record.risk_level,
            'hf_probability': prediction_record.heart_failure_probability,
            'ihd_probability': prediction_record.ihd_probability,
            'confidence': prediction_record.confidence,
            'explanation': prediction_record.explanation,
            'timestamp': prediction_record.created_at.isoformat(),
            'shap_values': prediction_record.shap_values.get('top_contributions', []) if prediction_record.shap_values else [],
            'shap_summary_plot_base64': prediction_record.shap_values.get('shap_summary_plot_base64') if prediction_record.shap_values else None,
        }
        
        clinician_data = {
            'name': f"{clinician.first_name} {clinician.last_name}" if clinician.first_name or clinician.last_name else clinician.username,
            'role': clinician.role.title(),
            'timestamp': datetime.utcnow().isoformat(),
        }
        
        # Generate report
        try:
            report_base64 = generate_clinical_report_base64(
                patient_data, 
                prediction_data, 
                clinician_data
            )
            
            filename = f"ClinicalReport_{patient.patient_code}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf"
            size_bytes = len(base64.b64decode(report_base64))
            
            logger.info(f"Report generated successfully: {filename}")
            
            return GenerateReportResponse(
                report_base64=report_base64,
                filename=filename,
                size_bytes=size_bytes,
                generated_at=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Error generating report: {e}")
            raise HTTPException(status_code=500, detail=f"Report generation failed: {str(e)}")
        
    finally:
        db_session.close()
