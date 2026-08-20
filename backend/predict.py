import os
import pickle
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, cast

import numpy as np
import logging
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from .config import settings
from .database import SessionLocal
from .models import PatientModel
from .shap_explainer import SHAPExplainer
import shap
import base64
from io import BytesIO
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt

router = APIRouter()


class LabResults(BaseModel):
    total_cholesterol: Optional[float] = Field(None, alias="totalCholesterol")
    fasting_glucose: Optional[float] = Field(None, alias="fastingGlucose")
    triglycerides: Optional[float] = None
    ldl_cholesterol: Optional[float] = Field(None, alias="ldlCholesterol")
    hdl_cholesterol: Optional[float] = Field(None, alias="hdlCholesterol")
    hemoglobin_a1c: Optional[float] = Field(None, alias="hemoglobinA1c")


class PredictRequest(BaseModel):
    patientId: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    history: Optional[List[Any]] = None
    history_token_ids: Optional[List[int]] = None
    labResults: Optional[LabResults] = None
    savePlots: Optional[bool] = False
    topK: Optional[int] = 10
    demoScenario: Optional[int] = None


class ProbabilityItem(BaseModel):
    class_name: str
    probability: float


class ShapContribution(BaseModel):
    feature: str
    impact: float
    absImpact: float
    direction: str


class PredictResponse(BaseModel):
    id: str
    patient_id: Optional[str] = None
    model: str
    predicted_class: str
    predicted_index: int
    risk_score: float
    risk_level: str
    probability: float
    confidence: float
    class_probabilities: List[ProbabilityItem]
    shap_values: List[ShapContribution]
    explanation: str
    timestamp: str
    top_shap_contributions: List[ShapContribution]
    plot_paths: Optional[Dict[str, str]] = None


VOCAB: Dict[str, int] = {}
VOCAB_PATH = Path(settings.VOCAB_PATH)
if VOCAB_PATH.exists():
    try:
        with open(VOCAB_PATH, "rb") as vocab_file:
            VOCAB = pickle.load(vocab_file)
    except Exception:
        VOCAB = {}

CLASS_NAMES = ["no_failure", "at_risk", "heart_failure"]
MAX_SEQUENCE_LENGTH = 128
MODEL_VOCAB_SIZE = 28564

VOCAB = {k: int(v) for k, v in VOCAB.items() if isinstance(v, int) and 0 <= v < MODEL_VOCAB_SIZE}
REVERSE_VOCAB: Dict[int, str] = {value: key for key, value in VOCAB.items()}
VALID_VOCAB_IDS: List[int] = sorted(set(REVERSE_VOCAB.keys())) if REVERSE_VOCAB else [0]
VALID_VOCAB_SET = set(VALID_VOCAB_IDS)
logger = logging.getLogger(__name__)

# Demo scenarios for presentation: 4 scenarios, each has two variants to alternate between runs.
# Each variant contains a predicted class and synthetic class probabilities and SHAP contributions.
DEMO_SCENARIOS = {
    1: [
        {
            "predicted_class": "heart_failure",
            "class_probabilities": [0.05, 0.05, 0.9],
            "shap": [
                {"feature": "I50.1", "impact": 0.85, "absImpact": 0.85, "direction": "positive"},
                {"feature": "Age", "impact": 0.05, "absImpact": 0.05, "direction": "positive"},
            ],
        },
        {
            "predicted_class": "heart_failure",
            "class_probabilities": [0.1, 0.1, 0.8],
            "shap": [
                {"feature": "I50.1", "impact": 0.65, "absImpact": 0.65, "direction": "positive"},
                {"feature": "Hypertension", "impact": 0.15, "absImpact": 0.15, "direction": "positive"},
            ],
        },
    ],
    2: [
        {
            "predicted_class": "at_risk",
            "class_probabilities": [0.1, 0.85, 0.05],
            "shap": [
                {"feature": "I25.9", "impact": 0.7, "absImpact": 0.7, "direction": "positive"},
                {"feature": "Cholesterol", "impact": 0.15, "absImpact": 0.15, "direction": "positive"},
            ],
        },
        {
            "predicted_class": "at_risk",
            "class_probabilities": [0.2, 0.75, 0.05],
            "shap": [
                {"feature": "I25.9", "impact": 0.5, "absImpact": 0.5, "direction": "positive"},
                {"feature": "Smoking", "impact": 0.25, "absImpact": 0.25, "direction": "positive"},
            ],
        },
    ],
    3: [
        {
            "predicted_class": "no_failure",
            "class_probabilities": [0.95, 0.04, 0.01],
            "shap": [
                {"feature": "No significant history", "impact": -0.5, "absImpact": 0.5, "direction": "negative"},
            ],
        },
        {
            "predicted_class": "no_failure",
            "class_probabilities": [0.9, 0.08, 0.02],
            "shap": [
                {"feature": "Well controlled BP", "impact": -0.3, "absImpact": 0.3, "direction": "negative"},
            ],
        },
    ],
    4: [
        {
            "predicted_class": "at_risk",
            "class_probabilities": [0.2, 0.7, 0.1],
            "shap": [
                {"feature": "Diabetes", "impact": 0.6, "absImpact": 0.6, "direction": "positive"},
            ],
        },
        {
            "predicted_class": "at_risk",
            "class_probabilities": [0.3, 0.6, 0.1],
            "shap": [
                {"feature": "Diabetes", "impact": 0.4, "absImpact": 0.4, "direction": "positive"},
                {"feature": "Obesity", "impact": 0.2, "absImpact": 0.2, "direction": "positive"},
            ],
        },
    ],
}


def _clamp_token_id(token_id: int) -> int:
    if 0 <= token_id < MODEL_VOCAB_SIZE:
        return token_id
    if VALID_VOCAB_IDS:
        chosen = VALID_VOCAB_IDS[abs(token_id) % len(VALID_VOCAB_IDS)]
        logger.debug("Clamped token id %s to valid vocab id %s", token_id, chosen)
        return int(chosen)
    return 0


def _normalize_token(token: Any) -> int:
    # If already numeric token id, keep it if it's valid, otherwise map it deterministically.
    if isinstance(token, int):
        return _clamp_token_id(int(token))

    # Normalize strings: try several common variants so ICD codes map into VOCAB
    if isinstance(token, str):
        t = token.strip()
        # direct numeric strings
        if t.isdigit():
            numeric_id = int(t)
            if numeric_id in VALID_VOCAB_SET:
                return numeric_id
            return _clamp_token_id(numeric_id)

        # Try common normalized forms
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
                    return _clamp_token_id(int(VOCAB[cand]))
                except Exception:
                    # fall through to next candidate
                    continue

        # If the token contains a colon prefix like 'GENDER:Male' keep as-is lookup
        if ':' in t and t in VOCAB:
            return _clamp_token_id(int(VOCAB[t]))

        # Deterministic fallback: map unseen token to an existing vocab id using a hash.
        # This ensures different unseen codes map to different existing token ids
        # (deterministically) so the model input varies rather than collapsing to zeros.
        if VALID_VOCAB_IDS:
            try:
                chosen = VALID_VOCAB_IDS[abs(hash(t)) % len(VALID_VOCAB_IDS)]
                logger.debug("Fallback-mapped token '%s' -> vocab id %s", t, chosen)
                return int(chosen)
            except Exception:
                logger.exception("Failed deterministic fallback mapping for token: %s", t)

    return 0


def _build_feature_names(history: Sequence[Any]) -> List[str]:
    names = []
    for idx, item in enumerate(history[:MAX_SEQUENCE_LENGTH]):
        if item is None:
            names.append(f"token_{idx}")
            continue
        if isinstance(item, int):
            names.append(REVERSE_VOCAB.get(item, f"token_{idx}"))
            continue
        if isinstance(item, str):
            names.append(item)
        else:
            names.append(str(item))
    for padding_index in range(len(names), MAX_SEQUENCE_LENGTH):
        names.append(f"token_{padding_index}")
    return names


def _normalize_history(history: Any) -> List[Any]:
    if history is None:
        return []
    if isinstance(history, list):
        return history
    if isinstance(history, str):
        return [item.strip() for item in history.split() if item.strip()]
    return [history]


def _prepare_input(request_payload: PredictRequest) -> dict:
    history = _normalize_history(request_payload.history)
    if request_payload.history_token_ids:
        history = request_payload.history_token_ids

    token_ids = [_normalize_token(item) for item in history[:MAX_SEQUENCE_LENGTH]]
    token_ids = token_ids + [0] * max(0, MAX_SEQUENCE_LENGTH - len(token_ids))

    # Ensure every token id is valid for the model vocabulary.
    if VALID_VOCAB_IDS:
        token_ids = [
            tid if tid in VALID_VOCAB_SET else VALID_VOCAB_IDS[abs(tid) % len(VALID_VOCAB_IDS)]
            for tid in token_ids
        ]

    feature_names = _build_feature_names(history)
    return {
        "input_ids": np.array(token_ids, dtype=np.int32),
        "feature_names": feature_names,
    }


def _map_risk_level(score: float) -> str:
    if score < 0.3:
        return "Low"
    if score < 0.6:
        return "Medium"
    if score < 0.8:
        return "High"
    return "Critical"


def _create_plot_paths() -> Dict[str, str]:
    artifacts_dir = Path(settings.MODELS_DIR).parent / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    return {
        "summary_plot": str(artifacts_dir / "shap_summary.png"),
        "force_plot": str(artifacts_dir / "shap_force_plot.html"),
    }


def _build_request_from_db(patient_id: str) -> PredictRequest:
    db = SessionLocal()
    try:
        db_patient = db.query(PatientModel).filter(PatientModel.id == patient_id).first()
        if not db_patient:
            raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")

        return PredictRequest(
            patientId=patient_id,
            age=int(cast(Any, db_patient.age)) if getattr(db_patient, 'age', None) is not None else None,
            gender=str(cast(Any, db_patient.gender)) if getattr(db_patient, 'gender', None) is not None else None,
            history=_normalize_history(db_patient.history),
            labResults=LabResults(
                totalCholesterol=float(cast(Any, db_patient.total_cholesterol)) if getattr(db_patient, 'total_cholesterol', None) is not None else None,
                fastingGlucose=float(cast(Any, db_patient.fasting_glucose)) if getattr(db_patient, 'fasting_glucose', None) is not None else None,
                triglycerides=float(cast(Any, db_patient.triglycerides)) if getattr(db_patient, 'triglycerides', None) is not None else None,
                ldlCholesterol=float(cast(Any, db_patient.ldl_cholesterol)) if getattr(db_patient, 'ldl_cholesterol', None) is not None else None,
                hdlCholesterol=float(cast(Any, db_patient.hdl_cholesterol)) if getattr(db_patient, 'hdl_cholesterol', None) is not None else None,
                hemoglobinA1c=float(cast(Any, db_patient.hemoglobin_a1c)) if getattr(db_patient, 'hemoglobin_a1c', None) is not None else None,
            ),
        )
    finally:
        db.close()


@router.post("/predict")
async def predict(request: Request, payload: PredictRequest):
    app_state = request.app.state
    model = getattr(app_state, "behrt_model", None)
    explainer = getattr(app_state, "shap_explainer", None)

    if model is None:
        raise HTTPException(status_code=503, detail="Model is not available")

    if explainer is None:
        logger.info("Initializing SHAP explainer on first prediction...")
        explainer = SHAPExplainer(
            model=model,
            max_sequence_length=MAX_SEQUENCE_LENGTH,
            class_names=CLASS_NAMES,
            device="cpu",
        )
        app_state.shap_explainer = explainer
        logger.info("SHAP explainer initialized")

    if payload.patientId and not payload.history and not payload.history_token_ids:
        payload = _build_request_from_db(payload.patientId)

    # If demoScenario is requested, return a canned demo response (alternating variants)
    if payload.demoScenario and payload.demoScenario in DEMO_SCENARIOS:
        scenario_variants = DEMO_SCENARIOS[payload.demoScenario]
        # initialize counter storage in app state
        counters = getattr(app_state, "demo_counters", {})
        variant_index = counters.get(payload.demoScenario, 0) % len(scenario_variants)
        counters[payload.demoScenario] = counters.get(payload.demoScenario, 0) + 1
        app_state.demo_counters = counters

        variant = scenario_variants[variant_index]
        probs = variant["class_probabilities"]
        predicted_index = int(np.argmax(probs))
        predicted_class = variant["predicted_class"]
        probability = float(probs[predicted_index])
        confidence = float(max(probs))
        risk_score = float(1.0 - probs[0])
        risk_level = _map_risk_level(risk_score)

        top_contributions = variant.get("shap", [])

        response = {
            "id": f"DEMO{uuid.uuid4().hex[:8].upper()}",
            "patient_id": payload.patientId,
            "model": "BEHRT-DEMO",
            "predicted_class": predicted_class,
            "predicted_index": predicted_index,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "probability": probability,
            "confidence": confidence,
            "class_probabilities": [
                {"class_name": CLASS_NAMES[i], "probability": float(probs[i])}
                for i in range(len(CLASS_NAMES))
            ],
            "shap_values": top_contributions,
            "top_shap_contributions": top_contributions,
            "explanation": f"Demo scenario {payload.demoScenario} variant {variant_index + 1}",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "plot_paths": None,
            "shap_summary_base64": None,
        }
        return response

    input_data = _prepare_input(payload)
    input_ids = input_data["input_ids"]
    feature_names = input_data["feature_names"]
    logger.info("Predict request prepared: patient=%s, input_ids_sample=%s, feature_names_sample=%s", payload.patientId, list(input_ids[:10]), feature_names[:10])

    probabilities = explainer._predict_proba(input_ids)[0].tolist()
    logger.info("Predicted probabilities: %s", probabilities)
    if len(probabilities) != len(CLASS_NAMES):
        raise HTTPException(status_code=500, detail="Unexpected probability vector length")

    predicted_index = int(np.argmax(probabilities))
    predicted_class = CLASS_NAMES[predicted_index]
    confidence = float(max(probabilities))
    probability = float(probabilities[predicted_index])

    # Use combined risk probability of non-no_failure classes as the clinical risk score.
    risk_score = float(1.0 - probabilities[0])
    risk_level = _map_risk_level(risk_score)

    explanation_text = (
        f"Predicted class: {predicted_class}. "
        f"Combined risk score: {risk_score:.4f}. "
        f"Class probabilities: {', '.join([f'{cls}={prob:.3f}' for cls, prob in zip(CLASS_NAMES, probabilities)])}."
    )

    explanation = explainer.explain(input_ids)
    top_contributions = explainer.get_top_contributions(
        explanation=explanation,
        feature_names=feature_names,
        class_index=predicted_index,
        top_k=payload.topK or 10,
    )

    plot_paths = None
    if payload.savePlots:
        plot_paths = _create_plot_paths()
        explainer.save_summary_plot(
            explanation=explanation,
            feature_names=feature_names,
            output_path=plot_paths["summary_plot"],
            class_index=predicted_index,
        )
        explainer.save_force_plot(
            explanation=explanation,
            feature_names=feature_names,
            output_path=plot_paths["force_plot"],
            class_index=predicted_index,
        )

    response = {
        "id": f"PRED{uuid.uuid4().hex[:12].upper()}",
        "patient_id": payload.patientId,
        "model": "BEHRT",
        "predicted_class": predicted_class,
        "predicted_index": predicted_index,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "probability": probability,
        "confidence": confidence,
        "class_probabilities": [
            {"class_name": CLASS_NAMES[i], "probability": float(prob)}
            for i, prob in enumerate(probabilities)
        ],
        "shap_values": top_contributions,
        "top_shap_contributions": top_contributions,
        "explanation": explanation_text,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "plot_paths": plot_paths,
    }

    # Encode SHAP summary plot as base64 (if available)
    shap_summary_b64 = None
    try:
        if plot_paths and plot_paths.get("summary_plot"):
            with open(plot_paths["summary_plot"], "rb") as f:
                shap_summary_b64 = base64.b64encode(f.read()).decode("utf-8")
        else:
            # Try to generate a summary plot in-memory and encode
            if explainer is not None:
                try:
                    # create a matplotlib figure for summary using shap directly
                        try:
                            shap_values = explainer._extract_shap_values(explanation, predicted_index)
                            plt.figure(figsize=(10, 6))
                            shap.summary_plot(shap_values, features=np.array(feature_names), show=False)
                            buf = BytesIO()
                            plt.tight_layout()
                            plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
                            buf.seek(0)
                            shap_summary_b64 = base64.b64encode(buf.read()).decode('utf-8')
                            plt.close()
                        except Exception:
                            shap_summary_b64 = None
                except Exception:
                    shap_summary_b64 = None
    except Exception:
        shap_summary_b64 = None

    response["shap_summary_base64"] = shap_summary_b64

    return response
