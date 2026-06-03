import datetime
from collections import defaultdict


def generate_insights(expenses: list, budgets: dict) -> list:
    insights = []
    today = datetime.date.today()
    current_month = today.strftime("%Y-%m")
    last_month = (today.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")

    current = defaultdict(float)
    previous = defaultdict(float)
    weekday_totals = defaultdict(float)
    weekday_counts = defaultdict(int)

    for e in expenses:
        month = e["date"][:7]
        cat = e["category"]
        if month == current_month:
            current[cat] += e["amount"]
        elif month == last_month:
            previous[cat] += e["amount"]
        try:
            d = datetime.date.fromisoformat(e["date"])
            weekday_totals[d.strftime("%A")] += e["amount"]
            weekday_counts[d.strftime("%A")] += 1
        except Exception:
            pass

    # Month-over-month comparison
    for cat in set(list(current.keys()) + list(previous.keys())):
        curr = current.get(cat, 0)
        prev = previous.get(cat, 0)
        if prev > 0 and curr > 0:
            change = ((curr - prev) / prev) * 100
            if abs(change) >= 15:
                if change > 0:
                    insights.append({
                        "type": "warning", "icon": "📈",
                        "text": f"{cat} spending up {change:.0f}% vs last month",
                        "detail": f"PKR {curr:,.0f} this month vs PKR {prev:,.0f} last month"
                    })
                else:
                    insights.append({
                        "type": "success", "icon": "📉",
                        "text": f"{cat} spending down {abs(change):.0f}% vs last month",
                        "detail": f"PKR {curr:,.0f} this month vs PKR {prev:,.0f} last month"
                    })

    # Budget warnings
    for cat, limit in budgets.items():
        spent = current.get(cat, 0)
        if limit > 0 and spent > 0:
            pct = (spent / limit) * 100
            if pct >= 100:
                insights.append({
                    "type": "danger", "icon": "🚨",
                    "text": f"Over budget on {cat}!",
                    "detail": f"Spent PKR {spent:,.0f} of PKR {limit:,.0f} limit ({pct:.0f}%)"
                })
            elif pct >= 80:
                insights.append({
                    "type": "warning", "icon": "⚠️",
                    "text": f"Approaching {cat} budget limit",
                    "detail": f"{pct:.0f}% used — PKR {limit - spent:,.0f} remaining"
                })

    # Top spending category this month
    if current:
        top_cat = max(current, key=current.get)
        insights.append({
            "type": "info", "icon": "🏆",
            "text": f"Top spend this month: {top_cat}",
            "detail": f"PKR {current[top_cat]:,.0f} total"
        })

    # Projected monthly total
    total_this_month = sum(current.values())
    if total_this_month > 0:
        days_elapsed = today.day
        daily_avg = total_this_month / days_elapsed
        days_in_month = (today.replace(month=today.month % 12 + 1, day=1) - datetime.timedelta(days=1)).day if today.month < 12 else 31
        days_left = days_in_month - days_elapsed
        projected = total_this_month + (daily_avg * days_left)
        insights.append({
            "type": "info", "icon": "📅",
            "text": f"Projected month-end total: PKR {projected:,.0f}",
            "detail": f"Based on PKR {daily_avg:,.0f}/day average ({days_elapsed} days tracked)"
        })

    # Highest spending day of week
    if weekday_totals:
        top_day = max(weekday_totals, key=weekday_totals.get)
        avg = weekday_totals[top_day] / max(weekday_counts[top_day], 1)
        insights.append({
            "type": "info", "icon": "📆",
            "text": f"You spend the most on {top_day}s",
            "detail": f"Average PKR {avg:,.0f} per {top_day}"
        })

    # No spending this month
    if not current:
        insights.append({
            "type": "info", "icon": "💡",
            "text": "No expenses recorded this month yet",
            "detail": "Start adding expenses to see insights"
        })

    return insights
