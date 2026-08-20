import logging
from pathlib import Path
from typing import Optional

import torch
from torch import nn
from transformers import BertConfig, BertModel

from .config import settings

logger = logging.getLogger(__name__)


class BEHRTModel(nn.Module):
    def __init__(self):
        super().__init__()

        config = BertConfig(
            vocab_size=28564,
            hidden_size=256,
            num_hidden_layers=4,
            num_attention_heads=8,
            intermediate_size=512,
            max_position_embeddings=512,
            type_vocab_size=2,
        )

        self.bert = BertModel(config)
        self.classifier = nn.Linear(config.hidden_size, 3)

    def forward(self, input_ids, attention_mask=None, token_type_ids=None):
        bert_out = self.bert(
            input_ids=input_ids,
            attention_mask=attention_mask,
            token_type_ids=token_type_ids,
        )
        cls = bert_out.last_hidden_state[:, 0, :]
        logits = self.classifier(cls)
        return logits


def load_behrt_model(path: Optional[str] = None, device: str = "cpu") -> BEHRTModel:
    model_path = path or settings.BEHRT_MODEL_PATH
    if not Path(model_path).exists():
        raise FileNotFoundError(f"BEHRT model file not found at '{model_path}'")

    model = BEHRTModel()
    state_dict = torch.load(model_path, map_location=device)
    model.load_state_dict(state_dict)
    model.to(device)
    model.eval()

    logger.info(f"Loaded BEHRT model from {model_path} on {device}")
    return model
