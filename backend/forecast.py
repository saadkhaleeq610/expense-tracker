import datetime
import numpy as np
from collections import defaultdict

import torch
import torch.nn as nn
from sklearn.linear_model import Ridge
from sklearn.preprocessing import PolynomialFeatures
from sklearn.pipeline import Pipeline


class ExpenseLSTM(nn.Module):
    def __init__(self, hidden_size=64, num_layers=2):
        super().__init__()
        self.lstm = nn.LSTM(1, hidden_size, num_layers, batch_first=True, dropout=0.2)
        self.fc   = nn.Linear(hidden_size, 1)

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.fc(out[:, -1, :])


def _train_lstm(amounts: list, epochs: int = 200) -> ExpenseLSTM:
    X = torch.tensor(amounts[:-1], dtype=torch.float32).unsqueeze(0).unsqueeze(-1)
    y = torch.tensor([amounts[-1]], dtype=torch.float32)

    model     = ExpenseLSTM()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=1e-4)
    criterion = nn.MSELoss()

    for _ in range(epochs):
        model.train()
        optimizer.zero_grad()
        loss = criterion(model(X).squeeze(), y)
        loss.backward()
        optimizer.step()

    return model


def _predict_lstm(model: ExpenseLSTM, amounts: list) -> float:
    model.eval()
    with torch.no_grad():
        X = torch.tensor(amounts, dtype=torch.float32).unsqueeze(0).unsqueeze(-1)
        return max(0.0, model(X).squeeze().item())


def _polynomial_ridge(amounts: list) -> float:
    X = np.array(range(len(amounts))).reshape(-1, 1)
    y = np.array(amounts)
    degree = min(3, len(amounts) - 1)
    pipe = Pipeline([("poly", PolynomialFeatures(degree=degree)), ("ridge", Ridge(alpha=1.0))])
    pipe.fit(X, y)
    return max(0.0, float(pipe.predict([[len(amounts)]])[0]))


def forecast_next_month(expenses: list) -> dict:
    today      = datetime.date.today()
    next_month = (today.replace(day=1) + datetime.timedelta(days=32)).strftime("%Y-%m")

    by_cat = defaultdict(lambda: defaultdict(float))
    for e in expenses:
        by_cat[e["category"]][e["date"][:7]] += e["amount"]

    results = {}
    for cat, monthly_data in by_cat.items():
        sorted_months = sorted(monthly_data.keys())
        amounts       = [monthly_data[m] for m in sorted_months]

        if len(amounts) >= 4:
            model  = _train_lstm(amounts)
            pred   = _predict_lstm(model, amounts)
            trend  = "up" if np.mean(np.diff(amounts)) > 0 else "down"
            method = "LSTM Neural Network"
        elif len(amounts) >= 2:
            pred   = _polynomial_ridge(amounts)
            trend  = "up" if amounts[-1] > amounts[0] else "down"
            method = "Polynomial Ridge Regression"
        else:
            pred   = amounts[0]
            trend  = "stable"
            method = "average"

        results[cat] = {
            "predicted": round(pred, 2),
            "method":    method,
            "trend":     trend,
            "history":   {m: round(monthly_data[m], 2) for m in sorted_months[-6:]},
        }

    return {"next_month": next_month, "categories": results}
