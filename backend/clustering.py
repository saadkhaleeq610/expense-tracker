import numpy as np
from collections import defaultdict
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

CATEGORIES = ["Food & Dining", "Transport", "Entertainment", "Shopping", "Bills & Utilities", "Health"]

PERSONAS = [
    {"name": "Balanced Spender",  "icon": "⚖️", "color": "#7c3aed", "tip": "Great financial balance! Keep tracking to stay on course."},
    {"name": "Food Enthusiast",   "icon": "🍔", "color": "#f97316", "tip": "You love food! Try meal prepping to cut costs by 20-30%."},
    {"name": "Commuter",          "icon": "🚗", "color": "#3b82f6", "tip": "High transport costs. Consider carpooling or monthly passes."},
    {"name": "Lifestyle Spender", "icon": "🛍️", "color": "#ec4899", "tip": "Shopping & entertainment heavy. Set a monthly fun budget."},
    {"name": "Bill Manager",      "icon": "💡", "color": "#14b8a6", "tip": "Bills dominate your budget. Shop around for cheaper plans."},
    {"name": "Health Conscious",  "icon": "💊", "color": "#22c55e", "tip": "Investing in health is always worth it. Great priority!"},
]

PROTOTYPES = np.array([
    [17, 17, 17, 17, 17, 15],
    [45, 10, 10, 15, 15,  5],
    [15, 45, 10, 10, 15,  5],
    [15, 10, 25, 30, 15,  5],
    [10, 10,  5, 10, 60,  5],
    [10, 10,  5, 10, 15, 50],
], dtype=float)


def get_spending_persona(expenses: list) -> dict:
    if not expenses:
        return {
            "persona": "Unknown", "icon": "❓", "color": "#64748b",
            "tip": "Add expenses to discover your spending persona.",
            "distribution": {c: 0.0 for c in CATEGORIES},
            "cluster": -1, "method": "N/A",
        }

    cat_totals = defaultdict(float)
    for e in expenses:
        cat_totals[e["category"]] += e["amount"]
    total = sum(cat_totals.values()) or 1

    distribution = {cat: round((cat_totals.get(cat, 0) / total) * 100, 1) for cat in CATEGORIES}
    vec = np.array([distribution[c] for c in CATEGORIES])
    cluster = int(np.argmin(np.linalg.norm(PROTOTYPES - vec, axis=1)))
    method = "Prototype Matching"

    if len(expenses) >= 10:
        try:
            monthly = defaultdict(lambda: defaultdict(float))
            monthly_totals = defaultdict(float)
            for e in expenses:
                monthly[e["date"][:7]][e["category"]] += e["amount"]
                monthly_totals[e["date"][:7]] += e["amount"]

            rows = []
            for period, cats in monthly.items():
                t = monthly_totals[period] or 1
                rows.append([cats.get(c, 0) / t * 100 for c in CATEGORIES])

            if len(rows) >= 3:
                scaler = StandardScaler()
                X = scaler.fit_transform(rows)
                k = min(4, len(rows))
                km = KMeans(n_clusters=k, random_state=42, n_init=10)
                km.fit(X)
                centroid = scaler.inverse_transform(km.cluster_centers_).mean(axis=0)
                cluster = int(np.argmin(np.linalg.norm(PROTOTYPES - centroid, axis=1)))
                method = "K-Means Clustering"
        except Exception:
            pass

    p = PERSONAS[cluster]
    return {
        "persona": p["name"], "icon": p["icon"],
        "color": p["color"], "tip": p["tip"],
        "distribution": distribution,
        "cluster": cluster, "method": method,
    }
