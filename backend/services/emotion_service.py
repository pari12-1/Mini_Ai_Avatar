from functools import lru_cache
import json
import logging
from pathlib import Path
import re

from huggingface_hub import snapshot_download
import numpy as np
from onnxruntime import InferenceSession, SessionOptions
from tokenizers import Tokenizer


MODEL_REPOSITORY = "onnx-community/emotion-english-distilroberta-base-ONNX"
MODEL_REVISION = "f4407dc20b99ae081ab2e4f089595e70c1609f59"
MODEL_FILE = "onnx/model_quantized.onnx"
logger = logging.getLogger(__name__)


EMOTION_MAP = {
    "joy": "happy",
    "love": "happy",

    "anger": "angry",
    "disgust": "angry",

    "sadness": "sad",

    "fear": "thinking",
    "surprise": "thinking",

    "neutral": "neutral",
}

# ------------------------------------------------------------
# Thinking Keywords
# ------------------------------------------------------------

THINKING_PATTERNS = [
    r"\blet me think\b",
    r"\bthinking\b",
    r"\bhmm\b",
    r"\bone moment\b",
    r"\bwait\b",
    r"\blet me check\b",
    r"\blet me see\b",
    r"\bi'm thinking\b",
    r"\bgive me a moment\b",
]


@lru_cache(maxsize=1)
def load_emotion_model():
    directory = Path(snapshot_download(
        MODEL_REPOSITORY,
        revision=MODEL_REVISION,
        allow_patterns=["config.json", "tokenizer.json", MODEL_FILE],
    ))
    tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=512)
    config = json.loads((directory / "config.json").read_text(encoding="utf-8"))

    options = SessionOptions()
    options.intra_op_num_threads = 2
    model = InferenceSession(
        str(directory / MODEL_FILE), sess_options=options, providers=["CPUExecutionProvider"]
    )
    return tokenizer, model, config["id2label"]


def detect_emotion(text: str):
    text = text.strip()
    if not text:
        return {"emotion": "neutral", "score": 1.0}
    if any(re.search(pattern, text, re.IGNORECASE) for pattern in THINKING_PATTERNS):
        return {"emotion": "thinking", "score": 1.0}

    try:
        tokenizer, model, labels = load_emotion_model()
        encoded = tokenizer.encode(text)
        inputs = {
            "input_ids": encoded.ids,
            "attention_mask": encoded.attention_mask,
            "token_type_ids": encoded.type_ids,
        }
        feed = {
            entry.name: np.asarray([inputs[entry.name]], dtype=np.int64)
            for entry in model.get_inputs()
        }
        logits = model.run(["logits"], feed)[0][0]
        label_index = int(logits.argmax())
        weights = np.exp(logits - logits[label_index])
        label = labels[str(label_index)].lower()
        score = round(float(1 / weights.sum()), 4)
    except Exception as error:
        logger.warning("Emotion classification unavailable (%s)", type(error).__name__)
        return {"emotion": "neutral", "score": 0.0}

    return {"emotion": EMOTION_MAP.get(label, "neutral"), "score": score}
