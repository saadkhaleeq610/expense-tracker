import os
import torch
from transformers import DistilBertTokenizer, DistilBertForSequenceClassification

MODEL_DIR = os.path.join(os.path.dirname(__file__), "saved_model")
CATEGORIES = ["Food & Dining", "Transport", "Entertainment", "Shopping", "Bills & Utilities", "Health"]

_tokenizer = None
_model = None


def load_model():
    global _tokenizer, _model
    if _model is None:
        _tokenizer = DistilBertTokenizer.from_pretrained(MODEL_DIR)
        _model = DistilBertForSequenceClassification.from_pretrained(MODEL_DIR)
        _model.eval()


def predict_category(description: str) -> str:
    load_model()
    inputs = _tokenizer(description, return_tensors="pt", truncation=True, padding=True, max_length=64)
    with torch.no_grad():
        outputs = _model(**inputs)
    predicted_id = torch.argmax(outputs.logits, dim=1).item()
    return CATEGORIES[predicted_id]
