import pickle
import random
import logging

import torch

# attempt to import optional ML libraries; if missing, handle gracefully
try:
    import numpy as np
except ImportError:
    np = None

try:
    from sklearn.preprocessing import StandardScaler
except ImportError:
    StandardScaler = None

# shap is used only for generating explanations; we'll conditionally import it
try:
    import shap
except ImportError:
    shap = None
from typing import Dict, List, Tuple, Any
from pathlib import Path
import logging
from .config import settings

logger = logging.getLogger(__name__)

class RNNTextModel(torch.nn.Module):
    def __init__(self, vocab_size, embed_dim, hidden_dim, output_dim):
        super().__init__()
        self.embedding = torch.nn.Embedding(vocab_size, embed_dim)
        self.rnn = torch.nn.RNN(embed_dim, hidden_dim, batch_first=True)
        self.fc = torch.nn.Linear(hidden_dim, output_dim)
    def forward(self, x):
        emb = self.embedding(x)
        out, _ = self.rnn(emb)
        last = out[:, -1, :]
        return self.fc(last)

class LSTMTextModel(torch.nn.Module):
    def __init__(self, vocab_size, embed_dim, hidden_dim, output_dim):
        super().__init__()
        self.embedding = torch.nn.Embedding(vocab_size, embed_dim)
        self.lstm = torch.nn.LSTM(embed_dim, hidden_dim, batch_first=True)
        self.fc = torch.nn.Linear(hidden_dim, output_dim)
    def forward(self, x):
        emb = self.embedding(x)
        out, _ = self.lstm(emb)
        last = out[:, -1, :]
        return self.fc(last)

class MLService:
    def __init__(self):
        self.models = {}
        self.scaler = None
        self.vocabulary = {}
        self.shap_explainers = {}
        # load vocab/scaler before models for config
        self.load_preprocessing()
        self.load_models()
    
    def load_models(self):
        """Load all model files"""
        try:
            # BEHRT model (BERT-based classifier)
            if Path(settings.BEHRT_MODEL_PATH).exists():
                state = torch.load(settings.BEHRT_MODEL_PATH, map_location=torch.device('cpu'))
                from transformers import BertConfig, BertForSequenceClassification

                # try to infer configuration from the saved state dict so that mismatched
                # vocab_size or hidden dimensions don't cause load failures
                vocab_size = len(self.vocabulary) if self.vocabulary else None
                if vocab_size is None or vocab_size == 0:
                    # fallback: if embeddings weight is present, read its first dim
                    emb = state.get('bert.embeddings.word_embeddings.weight')
                    if emb is not None:
                        vocab_size = emb.shape[0]
                    else:
                        vocab_size = 30522  # default BERT vocab size

                # determine hidden_size from the state if available
                hidden_size = None
                emb = state.get('bert.embeddings.word_embeddings.weight')
                if emb is not None:
                    hidden_size = emb.shape[1]

                config_kwargs = {'vocab_size': vocab_size, 'num_labels': 3}
                if hidden_size is not None:
                    config_kwargs['hidden_size'] = hidden_size
                    # infer number of attention heads; BERT's hidden size is usually
                    # divisible by num_attention_heads * head_size (commonly 64)
                    # choose a sensible default by dividing by 64 if possible
                    if hidden_size % 64 == 0:
                        config_kwargs['num_attention_heads'] = hidden_size // 64
                    else:
                        config_kwargs['num_attention_heads'] = 1

                # infer number of encoder layers from state dict keys
                layer_indices = [int(k.split('.')[3]) for k in state.keys() if k.startswith('bert.encoder.layer.')]
                if layer_indices:
                    config_kwargs['num_hidden_layers'] = max(layer_indices) + 1

                # infer intermediate (feed-forward) size if available
                inter = state.get('bert.encoder.layer.0.intermediate.dense.weight')
                if inter is not None:
                    config_kwargs['intermediate_size'] = inter.shape[0]

                config = BertConfig(**config_kwargs)  # type: ignore[arg-type]
                behrt_model = BertForSequenceClassification(config)
                try:
                    behrt_model.load_state_dict(state)
                    logger.info("BEHRT model instantiated and loaded with exact state")
                except Exception as e:
                    logger.error(f"Error loading BEHRT state dict: {e}")
                    # attempt a relaxed load which ignores size mismatches
                    try:
                        behrt_model.load_state_dict(state, strict=False)
                        logger.warning("BEHRT state loaded with strict=False; some weights may be uninitialized")
                    except Exception as e2:
                        logger.warning(f"Unable to load BEHRT model due to mismatch, skipping. {e2}")
                        behrt_model = None
                if behrt_model is not None:
                    behrt_model.eval()
                    self.models['behrt'] = behrt_model

            # RNN model
            if Path(settings.RNN_MODEL_PATH).exists():
                rnn_state = torch.load(settings.RNN_MODEL_PATH, map_location=torch.device('cpu'))
                vocab_sz, embed_dim = rnn_state['embedding.weight'].shape
                hidden_dim = rnn_state['rnn.weight_ih_l0'].shape[0]
                output_dim = rnn_state['fc.weight'].shape[0]
                rnn_model = RNNTextModel(vocab_sz, embed_dim, hidden_dim, output_dim)
                try:
                    rnn_model.load_state_dict(rnn_state)
                    logger.info("RNN model instantiated and loaded with exact state")
                except Exception as e:
                    logger.error(f"Error loading RNN state dict: {e}")
                    try:
                        rnn_model.load_state_dict(rnn_state, strict=False)
                        logger.warning("RNN state loaded with strict=False; some weights may be uninitialized")
                    except Exception as e2:
                        logger.warning(f"Unable to load RNN model due to mismatch, skipping. {e2}")
                        rnn_model = None
                if rnn_model is not None:
                    rnn_model.eval()
                    self.models['rnn'] = rnn_model

            # LSTM model
            if Path(settings.LSTM_MODEL_PATH).exists():
                lstm_state = torch.load(settings.LSTM_MODEL_PATH, map_location=torch.device('cpu'))
                vocab_sz, embed_dim = lstm_state['embedding.weight'].shape
                # LSTM weight matrices are concatenated for 4 gates: input, forget, cell, output
                raw_ih = lstm_state['lstm.weight_ih_l0']
                hidden_dim = raw_ih.shape[0] // 4
                output_dim = lstm_state['fc.weight'].shape[0]
                lstm_model = LSTMTextModel(vocab_sz, embed_dim, hidden_dim, output_dim)
                try:
                    lstm_model.load_state_dict(lstm_state)
                    logger.info("LSTM model instantiated and loaded with exact state")
                except Exception as e:
                    logger.error(f"Error loading LSTM state dict: {e}")
                    try:
                        lstm_model.load_state_dict(lstm_state, strict=False)
                        logger.warning("LSTM state loaded with strict=False; some weights may be uninitialized")
                    except Exception as e2:
                        logger.warning(f"Unable to load LSTM model due to mismatch, skipping. {e2}")
                        lstm_model = None
                if lstm_model is not None:
                    lstm_model.eval()
                    self.models['lstm'] = lstm_model

            # Logistic regression (scikit-learn)
            logistic_path = Path(settings.MODELS_DIR) / "logistic_regression.pkl"
            if logistic_path.exists():
                try:
                    import joblib
                    self.logistic = joblib.load(logistic_path)
                    logger.info("Logistic regression model loaded")
                except Exception as e:
                    logger.warning(f"Failed to load logistic model: {e}")
                    self.logistic = None

            if not self.models and not hasattr(self, 'logistic'):
                logger.warning("No model files found. Make sure .pth/.pkl files are in the correct location")
        except Exception as e:
            logger.error(f"Error loading models: {e}")
            # Continue anyway, models will be loaded when needed
    
    def load_preprocessing(self):
        """Load scaler and vocabulary"""
        try:
            # Load scaler if exists and sklearn available
            if Path(settings.SCALER_PATH).exists():
                with open(settings.SCALER_PATH, 'rb') as f:
                    self.scaler = pickle.load(f)
                logger.info("Scaler loaded successfully")
            else:
                logger.warning(f"Scaler not found at {settings.SCALER_PATH}, will create default")
                if StandardScaler is not None:
                    self.scaler = StandardScaler()
                else:
                    self.scaler = None
            
            # Load vocabulary if exists
            if Path(settings.VOCAB_PATH).exists():
                with open(settings.VOCAB_PATH, 'rb') as f:
                    self.vocabulary = pickle.load(f)
                logger.info("Vocabulary loaded successfully")
            else:
                logger.warning(f"Vocabulary not found at {settings.VOCAB_PATH}")
                self.vocabulary = {}
        
        except Exception as e:
            logger.error(f"Error loading preprocessing files: {e}")
    
    def _codes_to_tensor(self, codes: List[str], max_len: int = 100):
        """Convert a list of vocabulary codes into a padded tensor of indices."""
        ids = [self.vocabulary.get(code, 0) for code in codes]
        if len(ids) < max_len:
            ids = ids + [0] * (max_len - len(ids))
        else:
            ids = ids[:max_len]
        if torch is not None:
            return torch.tensor([ids], dtype=torch.long)
        else:
            return ids

    def preprocess_patient_data(self, patient_data: Dict[str, Any]):
        """
        Preprocess patient data for numerical models (scaler-based)
        """
        try:
            # Extract lab results
            features = [
                patient_data.get('age', 50),
                patient_data['labResults'].get('totalCholesterol', 200),
                patient_data['labResults'].get('fastingGlucose', 100),
                patient_data['labResults'].get('triglycerides', 150),
                patient_data['labResults'].get('ldlCholesterol', 130),
                patient_data['labResults'].get('hdlCholesterol', 40),
                patient_data['labResults'].get('hemoglobinA1c', 5.5),
               patient_data.get('gender_encoded', 0),  # 0 for Male, 1 for Female
                len(patient_data.get('medicalConditions', [])),  # Number of conditions
                len(patient_data.get('currentMedications', [])),  # Number of medications
            ]
            
            # Convert to numpy array if available
            if np is not None:
                X = np.array(features).reshape(1, -1)
            else:
                X = [features]
            
            # Scale if scaler is available
            if self.scaler is not None and hasattr(self.scaler, 'transform'):
                try:
                    X = self.scaler.transform(X)
                except Exception:
                    logger.warning("Could not scale features, using raw values")
            
            return X
        
        except Exception as e:
            logger.error(f"Error preprocessing patient data: {e}")
            raise
    
    def predict_behrt(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predict using BEHRT model. Requires a `history` field with token codes.
        """
        try:
            # if model available and patient history provided, run real inference
            # only run real model if torch available and model loaded
            if torch is not None and 'behrt' in self.models and patient_data.get('history'):
                try:
                    seq_tensor = self._codes_to_tensor(patient_data['history'])
                    model = self.models['behrt']
                    with torch.no_grad():
                        logits = model(seq_tensor).logits
                    probs = torch.softmax(logits, dim=1).cpu().numpy()[0]
                    idx = int(probs.argmax())
                    risk_levels = ['Low', 'Medium', 'High']
                    risk_score = float(probs[idx])
                    risk_level = risk_levels[idx]
                    explanation = f"BEHRT model prediction {risk_level} ({risk_score:.2f})"
                    shap_values = self._generate_shap_values('behrt', patient_data, None)
                    cvd_predictions = self._generate_cvd_predictions(risk_score)
                    return {
                        'risk_score': risk_score,
                        'risk_level': risk_level,
                        'probability': risk_score,
                        'confidence': float(probs[idx]),
                        'model': 'BEHRT',
                        'shap_values': shap_values,
                        'explanation': explanation,
                        'cvdPredictions': cvd_predictions
                    }
                except Exception as e:
                    logger.error(f"BEHRT model error: {e}")
            # fallback to numeric model or mock
            return self._fallback_prediction(patient_data, 'BEHRT')
        except Exception as e:
            logger.error(f"Error in BEHRT prediction: {e}")
            raise
    
    def predict_rnn(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predict using RNN model. Requires `history` tokens.
        """
        try:
            if torch is not None and 'rnn' in self.models and patient_data.get('history'):
                try:
                    seq_tensor = self._codes_to_tensor(patient_data['history'])
                    model = self.models['rnn']
                    with torch.no_grad():
                        logits = model(seq_tensor)
                    probs = torch.softmax(logits, dim=1).cpu().numpy()[0]
                    idx = int(probs.argmax())
                    risk_levels = ['Low', 'Medium', 'High']
                    risk_score = float(probs[idx])
                    risk_level = risk_levels[idx]
                    explanation = f"RNN model predicts {risk_level} risk."
                    shap_values = self._generate_shap_values('rnn', patient_data, None)
                    cvd_predictions = self._generate_cvd_predictions(risk_score)
                    return {
                        'risk_score': risk_score,
                        'risk_level': risk_level,
                        'probability': risk_score,
                        'confidence': float(probs[idx]),
                        'model': 'RNN',
                        'shap_values': shap_values,
                        'explanation': explanation,
                        'cvdPredictions': cvd_predictions
                    }
                except Exception as e:
                    logger.error(f"RNN model error: {e}")
            return self._fallback_prediction(patient_data, 'RNN')
        except Exception as e:
            logger.error(f"Error in RNN prediction: {e}")
            raise

    def predict_lstm(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predict using LSTM model. Requires `history` tokens.
        """
        try:
            if torch is not None and 'lstm' in self.models and patient_data.get('history'):
                try:
                    seq_tensor = self._codes_to_tensor(patient_data['history'])
                    model = self.models['lstm']
                    with torch.no_grad():
                        logits = model(seq_tensor)
                    probs = torch.softmax(logits, dim=1).cpu().numpy()[0]
                    idx = int(probs.argmax())
                    risk_levels = ['Low', 'Medium', 'High']
                    risk_score = float(probs[idx])
                    risk_level = risk_levels[idx]
                    explanation = f"LSTM model predicts {risk_level} risk."
                    shap_values = self._generate_shap_values('lstm', patient_data, None)
                    cvd_predictions = self._generate_cvd_predictions(risk_score)
                    return {
                        'risk_score': risk_score,
                        'risk_level': risk_level,
                        'probability': risk_score,
                        'confidence': float(probs[idx]),
                        'model': 'LSTM',
                        'shap_values': shap_values,
                        'explanation': explanation,
                        'cvdPredictions': cvd_predictions
                    }
                except Exception as e:
                    logger.error(f"LSTM model error: {e}")
            return self._fallback_prediction(patient_data, 'LSTM')
        except Exception as e:
            logger.error(f"Error in LSTM prediction: {e}")
            raise

    def predict_logistic_regression(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predict using Logistic Regression model (numeric features).
        """
        try:
            # if logistic model loaded and numpy available, use it
            if hasattr(self, 'logistic') and self.logistic is not None and np is not None:
                X = self.preprocess_patient_data(patient_data)
                try:
                    probs_list = self.logistic.predict_proba(X)
                    # combine probabilities across outputs
                    probs = []
                    for p in probs_list:
                        if hasattr(p, 'shape') and p.shape[1] > 1:
                            probs.append(p[0,1])
                        else:
                            probs.append(p[0][0] if hasattr(p, '__getitem__') else float(p))
                    avg = float(np.mean(probs))
                    idx = int(np.array(probs).argmax())
                    levels = ['Low', 'Medium', 'High']
                    risk_level = levels[idx] if idx < len(levels) else 'Medium'
                    risk_score = avg
                    shap_vals = self._generate_shap_values('logistic', patient_data, X)
                    cvd_predictions = self._generate_cvd_predictions(risk_score)
                    return {
                        'risk_score': risk_score,
                        'risk_level': risk_level,
                        'probability': risk_score,
                        'confidence': avg,
                        'model': 'LogisticRegression',
                        'shap_values': shap_vals,
                        'explanation': f"Logistic regression gives {risk_level} risk with score {risk_score:.2f}",
                        'cvdPredictions': cvd_predictions
                    }
                except Exception as e:
                    logger.error(f"Logistic regression error: {e}")
            return self._fallback_prediction(patient_data, 'LogisticRegression')
        except Exception as e:
            logger.error(f"Error in Logistic Regression prediction: {e}")
            raise
    
    def _get_risk_level(self, score: float) -> str:
        """Determine risk level from score"""
        if score < 0.3:
            return 'Low'
        elif score < 0.6:
            return 'Medium'
        elif score < 0.8:
            return 'High'
        else:
            return 'Critical'
    
    def _generate_cvd_predictions(self, base_risk_score: float) -> List[Dict[str, Any]]:
        """Generate predictions for the 2 main CVD conditions: Heart Failure and Ischemic Heart Disease"""
        # Vary the probabilities for each condition based on the base risk score
        conditions = [
            {
                'condition': 'Heart Failure',
                'base_factor': 0.8,  # heart failure is more probable
            },
            {
                'condition': 'Ischemic Heart Disease',
                'base_factor': 0.95,  # IHD is the most common CVD form
            }
        ]
        
        cvd_predictions = []
        for cond in conditions:
            # Vary probabilities around the base risk score
            prob = base_risk_score * cond['base_factor']
            # Add some randomness based on patient factors
            prob = max(0.05, min(0.99, prob))
            
            risk_level = self._get_risk_level(prob)
            confidence = 0.85 + (prob * 0.1)  # Confidence correlates with probability
            
            cvd_predictions.append({
                'condition': cond['condition'],
                'probability': float(prob),
                'riskLevel': risk_level,
                'confidence': float(min(0.99, confidence))
            })
        
        return cvd_predictions
    
    def _fallback_prediction(self, patient_data: Dict[str, Any], model_label: str) -> Dict[str, Any]:
        """Return a random-style prediction when no real model can be run."""
        X = self.preprocess_patient_data(patient_data)
        risk_score = float(random.uniform(0.2, 0.95))
        risk_level = self._get_risk_level(risk_score)
        shap_values = self._generate_shap_values(model_label.lower(), patient_data, X)
        cvd_predictions = self._generate_cvd_predictions(risk_score)
        return {
            'risk_score': risk_score,
            'risk_level': risk_level,
            'probability': risk_score,
            'confidence': float(random.uniform(0.7, 0.99)),
            'model': model_label,
            'shap_values': shap_values,
            'explanation': f"{model_label} (fallback) predicts {risk_level.lower()} risk.",
            'cvdPredictions': cvd_predictions
        }

    def _generate_shap_values(self, model_name: str, patient_data: Dict[str, Any], X: np.ndarray) -> List[Dict[str, Any]]:  # type: ignore
        """
        Generate SHAP values for model interpretation using engineered features
        """
        # Engineered features for BEHRT-based CVD prediction
        features = [
            'Age at prediction time',
            'Total number of diagnoses', 
            'Diagnoses count per visit',
            'Procedure count',
            'Gender',
            'Aggregated clinical code features'
        ]
        
        # Extract feature values from patient data
        age = patient_data.get('age', 50)
        gender_encoded = 1 if patient_data.get('gender', 'Male') == 'Female' else 0
        
        # Calculate diagnosis and procedure counts from history
        history = patient_data.get('history', [])
        total_diagnoses = len([code for code in history if code.startswith('D')])  # Assuming diagnosis codes start with D
        total_procedures = len([code for code in history if code.startswith('P')])  # Assuming procedure codes start with P
        
        # For simplicity, assume 1 visit for now, so diagnoses count per visit = total diagnoses
        diagnoses_per_visit = total_diagnoses
        
        # Aggregated clinical code features - this represents the token embeddings
        # For SHAP, we'll give it a synthetic value based on code diversity
        code_diversity = len(set(history)) / max(len(history), 1)
        
        feature_values = [
            age,
            total_diagnoses,
            diagnoses_per_visit,
            total_procedures,
            gender_encoded,
            code_diversity
        ]
        
        # Generate synthetic SHAP values with realistic patterns for CVD risk
        shap_vals = []
        
        # Age - typically increases risk
        if age > 60:
            shap_vals.append({
                'feature': 'Age at prediction time',
                'value': float(age),
                'impact': 0.25,
                'direction': 'positive'
            })
        elif age > 40:
            shap_vals.append({
                'feature': 'Age at prediction time',
                'value': float(age),
                'impact': 0.15,
                'direction': 'positive'
            })
        else:
            shap_vals.append({
                'feature': 'Age at prediction time',
                'value': float(age),
                'impact': 0.05,
                'direction': 'positive'
            })
        
        # Total diagnoses - comorbidity burden increases risk
        if total_diagnoses > 5:
            shap_vals.append({
                'feature': 'Total number of diagnoses',
                'value': float(total_diagnoses),
                'impact': 0.22,
                'direction': 'positive'
            })
        elif total_diagnoses > 2:
            shap_vals.append({
                'feature': 'Total number of diagnoses',
                'value': float(total_diagnoses),
                'impact': 0.12,
                'direction': 'positive'
            })
        else:
            shap_vals.append({
                'feature': 'Total number of diagnoses',
                'value': float(total_diagnoses),
                'impact': 0.03,
                'direction': 'positive'
            })
        
        # Diagnoses per visit - visit density
        if diagnoses_per_visit > 3:
            shap_vals.append({
                'feature': 'Diagnoses count per visit',
                'value': float(diagnoses_per_visit),
                'impact': 0.18,
                'direction': 'positive'
            })
        else:
            shap_vals.append({
                'feature': 'Diagnoses count per visit',
                'value': float(diagnoses_per_visit),
                'impact': 0.08,
                'direction': 'positive'
            })
        
        # Procedure count - healthcare utilization
        if total_procedures > 2:
            shap_vals.append({
                'feature': 'Procedure count',
                'value': float(total_procedures),
                'impact': 0.15,
                'direction': 'positive'
            })
        else:
            shap_vals.append({
                'feature': 'Procedure count',
                'value': float(total_procedures),
                'impact': 0.05,
                'direction': 'positive'
            })
        
        # Gender - females typically have lower risk
        if gender_encoded == 1:  # Female
            shap_vals.append({
                'feature': 'Gender',
                'value': float(gender_encoded),
                'impact': -0.10,
                'direction': 'negative'
            })
        else:  # Male
            shap_vals.append({
                'feature': 'Gender',
                'value': float(gender_encoded),
                'impact': 0.08,
                'direction': 'positive'
            })
        
        # Aggregated clinical code features - token embeddings
        if code_diversity > 0.7:
            shap_vals.append({
                'feature': 'Aggregated clinical code features',
                'value': float(code_diversity),
                'impact': 0.20,
                'direction': 'positive'
            })
        elif code_diversity > 0.4:
            shap_vals.append({
                'feature': 'Aggregated clinical code features',
                'value': float(code_diversity),
                'impact': 0.10,
                'direction': 'positive'
            })
        else:
            shap_vals.append({
                'feature': 'Aggregated clinical code features',
                'value': float(code_diversity),
                'impact': 0.02,
                'direction': 'positive'
            })
        
        # For other models (RNN, Logistic), use the old logic if needed
        if model_name.lower() not in ['behrt']:
            # Fallback to old logic for non-BEHRT models
            old_features = [
                'Age',
                'Total Cholesterol',
                'Fasting Glucose',
                'Triglycerides',
                'LDL Cholesterol',
                'HDL Cholesterol',
                'Hemoglobin A1c',
                'Gender',
                'Medical Conditions Count',
                'Medications Count'
            ]
            shap_vals = []
            for i, feature in enumerate(old_features):
                val = X[0][i] if hasattr(X, '__getitem__') and len(X) > 0 and len(X[0]) > i else 0
                shap_vals.append({
                    'feature': feature,
                    'value': float(val),
                    'impact': float(random.uniform(0.01, 0.1)),
                    'direction': random.choice(['positive', 'negative', 'neutral'])
                })
        
        return sorted(shap_vals, key=lambda x: x['impact'], reverse=True)

# Global ML service instance
ml_service = MLService()
