import os
import pickle
import numpy as np
from sklearn.ensemble import IsolationForest

MODEL_DIR = os.path.join(os.path.dirname(__file__), "anomaly_models")
MIN_SAMPLES = 5


def _model_path(category: str) -> str:
    os.makedirs(MODEL_DIR, exist_ok=True)
    return os.path.join(MODEL_DIR, category.replace(" ", "_").replace("&", "and") + ".pkl")


def _train_and_save(category: str, amounts: list) -> IsolationForest:
    X = np.array(amounts).reshape(-1, 1)
    model = IsolationForest(contamination=0.15, random_state=42)
    model.fit(X)
    with open(_model_path(category), "wb") as f:
        pickle.dump(model, f)
    return model


def _load_model(category: str):
    path = _model_path(category)
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return pickle.load(f)


def retrain_category(category: str, amounts: list):
    if len(amounts) >= MIN_SAMPLES:
        _train_and_save(category, amounts)


def check_anomaly(category: str, amount: float, category_amounts: list) -> dict:
    if len(category_amounts) < MIN_SAMPLES:
        return {"is_anomaly": False, "reason": "", "score": 0.0}

    model = _load_model(category) or _train_and_save(category, category_amounts)
    score = model.decision_function([[amount]])[0]
    prediction = model.predict([[amount]])[0]
    is_anom = prediction == -1

    mean = float(np.mean(category_amounts))
    reason = ""
    if is_anom:
        ratio = amount / mean if mean > 0 else 1
        if amount > mean:
            reason = f"{ratio:.1f}x your average {category} expense (avg: PKR {mean:,.0f})"
        else:
            reason = f"Unusually low for {category} (avg: PKR {mean:,.0f})"

    return {"is_anomaly": is_anom, "reason": reason, "score": round(float(score), 4)}


def scan_all_anomalies(expenses: list) -> list:
    from collections import defaultdict
    by_cat = defaultdict(list)
    for e in expenses:
        by_cat[e["category"]].append(e["amount"])

    flagged = []
    for e in expenses:
        cat = e["category"]
        amounts = by_cat[cat]
        if len(amounts) < MIN_SAMPLES:
            continue
        result = check_anomaly(cat, e["amount"], amounts)
        if result["is_anomaly"]:
            flagged.append({**e, "reason": result["reason"], "score": result["score"]})

    return flagged
