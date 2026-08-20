import os
import logging
from pathlib import Path
from typing import List, Optional, Sequence

import numpy as np
import shap
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

logger = logging.getLogger(__name__)


def _build_attention_mask(input_ids: np.ndarray) -> np.ndarray:
    return (input_ids != 0).astype(np.int64)


class SHAPExplainer:
    def __init__(self, model, max_sequence_length: int = 128, class_names: Optional[List[str]] = None, device: str = "cpu"):
        self.model = model
        self.device = device
        self.max_sequence_length = max_sequence_length
        self.class_names = class_names or ["no_failure", "at_risk", "heart_failure"]

        background = np.zeros((10, self.max_sequence_length), dtype=np.int32)
        masker = shap.maskers.Independent(background)
        self.explainer = shap.Explainer(self._predict_proba, masker=masker, output_names=self.class_names)
        logger.info("SHAP explainer created for BEHRT model")

    def _predict_proba(self, input_ids: np.ndarray) -> np.ndarray:
        if input_ids.ndim == 1:
            input_ids = input_ids[np.newaxis, :]

        tensor_ids = torch.tensor(input_ids, dtype=torch.long, device=self.device)
        attention_mask = torch.tensor(_build_attention_mask(input_ids), dtype=torch.long, device=self.device)

        with torch.no_grad():
            logits = self.model(input_ids=tensor_ids, attention_mask=attention_mask)
            probabilities = torch.softmax(logits, dim=-1).cpu().numpy()

        return probabilities

    def explain(self, input_ids: np.ndarray):
        if input_ids.ndim == 1:
            input_ids = input_ids[np.newaxis, :]
        explanation = self.explainer(input_ids)
        return explanation

    def _extract_shap_values(self, explanation, class_index: int):
        values = explanation.values
        if isinstance(values, list):
            values = values[class_index]
            values = np.asarray(values)
            if values.ndim == 2:
                return values[0]
            return values

        values = np.asarray(values)
        if values.ndim == 3:
            # shape is usually (n_samples, n_features, n_classes)
            return values[0, :, class_index]
        if values.ndim == 2:
            if values.shape[0] == 1:
                return values[0]
            if values.shape[1] == len(self.class_names):
                return values[0, :, class_index]
            return values[0]
        return values

    def get_top_contributions(self, explanation, feature_names: Sequence[str], class_index: int = 2, top_k: int = 10):
        shap_values = self._extract_shap_values(explanation, class_index)
        features = []
        for name, value in zip(feature_names, shap_values):
            features.append({
                "feature": str(name),
                "impact": float(value),
                "absImpact": float(abs(value)),
                "direction": "positive" if value >= 0 else "negative",
            })
        features.sort(key=lambda row: row["absImpact"], reverse=True)
        return features[:top_k]

    def save_summary_plot(self, explanation, feature_names: Sequence[str], output_path: str, class_index: int = 2):
        os.makedirs(Path(output_path).parent, exist_ok=True)
        shap_values = self._extract_shap_values(explanation, class_index)
        plt.figure(figsize=(10, 6))
        shap.summary_plot(shap_values, features=np.array(feature_names), show=False)
        plt.tight_layout()
        plt.savefig(output_path, dpi=200)
        plt.close()
        logger.info(f"SHAP summary plot saved to {output_path}")
        return output_path

    def save_force_plot(self, explanation, feature_names: Sequence[str], output_path: str, class_index: int = 2):
        os.makedirs(Path(output_path).parent, exist_ok=True)
        base_values = explanation.base_values
        if isinstance(base_values, list):
            base_value = base_values[class_index][0]
        else:
            base_values = np.asarray(base_values)
            base_value = base_values[0, class_index] if base_values.ndim == 2 else base_values[class_index]

        shap_values = self._extract_shap_values(explanation, class_index)
        shap_values = np.asarray(shap_values)
        if shap_values.ndim == 1:
            shap_values = shap_values[np.newaxis, :]

        force_plot = shap.force_plot(base_value, shap_values, feature_names=feature_names, matplotlib=False)
        shap.save_html(output_path, force_plot)
        logger.info(f"SHAP force plot saved to {output_path}")
        return output_path
