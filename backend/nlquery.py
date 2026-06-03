import datetime
import re
from collections import defaultdict

CAT_KEYWORDS = {
    "Food & Dining":     ["food", "dining", "restaurant", "eat", "lunch", "dinner", "breakfast", "meal", "snack", "coffee", "cafe"],
    "Transport":         ["transport", "travel", "uber", "careem", "fuel", "petrol", "car", "bus", "taxi", "ride", "commute"],
    "Entertainment":     ["entertainment", "movie", "netflix", "game", "fun", "music", "concert", "spotify", "show"],
    "Shopping":          ["shopping", "clothes", "shop", "buy", "purchase", "amazon", "daraz", "store"],
    "Bills & Utilities": ["bill", "utility", "electricity", "internet", "rent", "wifi", "gas", "water", "phone"],
    "Health":            ["health", "medical", "doctor", "medicine", "gym", "pharmacy", "hospital", "fitness"],
}


def parse_query(query: str, expenses: list) -> dict:
    q = query.lower().strip()
    today = datetime.date.today()
    current_month = today.strftime("%Y-%m")
    last_month = (today.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")

    # Time filter
    if "today" in q:
        date_filter = lambda d: d == str(today)
        period = "today"
    elif "yesterday" in q:
        yesterday = str(today - datetime.timedelta(days=1))
        date_filter = lambda d: d == yesterday
        period = "yesterday"
    elif "this week" in q:
        week_start = today - datetime.timedelta(days=today.weekday())
        date_filter = lambda d: d >= str(week_start)
        period = "this week"
    elif "last week" in q:
        ws = today - datetime.timedelta(days=today.weekday() + 7)
        we = ws + datetime.timedelta(days=6)
        date_filter = lambda d: str(ws) <= d <= str(we)
        period = "last week"
    elif "last month" in q:
        date_filter = lambda d: d.startswith(last_month)
        period = "last month"
    elif "this month" in q or "current month" in q:
        date_filter = lambda d: d.startswith(current_month)
        period = "this month"
    else:
        date_filter = lambda d: True
        period = "all time"

    # Category filter
    cat_filter = None
    for cat, keywords in CAT_KEYWORDS.items():
        if any(kw in q for kw in keywords):
            cat_filter = cat
            break

    # Count / most / average / highest intent
    intent = "total"
    if re.search(r"\b(how many|count|number of)\b", q):
        intent = "count"
    elif re.search(r"\b(average|avg|mean)\b", q):
        intent = "average"
    elif re.search(r"\b(most|highest|biggest|largest)\b", q):
        intent = "max"
    elif re.search(r"\b(least|lowest|smallest|minimum)\b", q):
        intent = "min"

    # Apply filters
    filtered = [e for e in expenses if date_filter(e["date"])]
    if cat_filter:
        filtered = [e for e in filtered if e["category"] == cat_filter]

    total = sum(e["amount"] for e in filtered)
    count = len(filtered)
    cat_part = f" on {cat_filter}" if cat_filter else ""

    if count == 0:
        answer = f"No expenses found{cat_part} for {period}."
    elif intent == "count":
        answer = f"You have {count} transaction{'s' if count != 1 else ''}{cat_part} {period}."
    elif intent == "average":
        avg = total / count
        answer = f"Your average expense{cat_part} {period} is PKR {avg:,.0f}."
    elif intent == "max":
        top = max(filtered, key=lambda e: e["amount"])
        answer = f"Your highest expense{cat_part} {period} was \"{top['description']}\" at PKR {top['amount']:,.0f}."
    elif intent == "min":
        bot = min(filtered, key=lambda e: e["amount"])
        answer = f"Your lowest expense{cat_part} {period} was \"{bot['description']}\" at PKR {bot['amount']:,.0f}."
    else:
        answer = f"You spent PKR {total:,.0f}{cat_part} {period} across {count} transaction{'s' if count != 1 else ''}."

    return {
        "answer": answer,
        "total": round(total, 2),
        "count": count,
        "category": cat_filter,
        "period": period,
        "expenses": filtered[:5],
    }
