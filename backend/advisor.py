import os
import json
from dotenv import load_dotenv
load_dotenv()
from typing import TypedDict, AsyncGenerator
from collections import defaultdict
import datetime
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage


class AdvisorState(TypedDict):
    expenses_summary: str
    budget_info: str
    analyst_output: str
    advisor_output: str
    coach_output: str
    final_advice: str


def _build_graph(llm: ChatGroq):
    def analyst_node(state: AdvisorState) -> AdvisorState:
        res = llm.invoke([
            SystemMessage(content="You are a financial data analyst. Analyze spending patterns, identify top categories, trends, and anomalies. Be concise and data-driven. Use bullet points."),
            HumanMessage(content=f"Analyze this expense data:\n{state['expenses_summary']}")
        ])
        return {**state, "analyst_output": res.content}

    def advisor_node(state: AdvisorState) -> AdvisorState:
        res = llm.invoke([
            SystemMessage(content="You are a budget advisor. Review budget compliance and give 3-4 specific, actionable budget recommendations. Be direct."),
            HumanMessage(content=f"Budget info:\n{state['budget_info']}\n\nSpending analysis:\n{state['analyst_output']}")
        ])
        return {**state, "advisor_output": res.content}

    def coach_node(state: AdvisorState) -> AdvisorState:
        res = llm.invoke([
            SystemMessage(content="You are a savings coach. Identify exactly 4 specific money-saving opportunities with estimated savings amounts. Be practical and numbered."),
            HumanMessage(content=f"Spending data:\n{state['expenses_summary']}\n\nBudget review:\n{state['advisor_output']}")
        ])
        return {**state, "coach_output": res.content}

    def summary_node(state: AdvisorState) -> AdvisorState:
        res = llm.invoke([
            SystemMessage(content="You are a senior financial advisor. Compile a final report with three sections: **Financial Overview**, **Key Recommendations**, **30-Day Action Plan**. Make it motivating and actionable."),
            HumanMessage(content=f"Analysis: {state['analyst_output']}\nBudget Review: {state['advisor_output']}\nSavings Tips: {state['coach_output']}")
        ])
        return {**state, "final_advice": res.content}

    graph = StateGraph(AdvisorState)
    graph.add_node("analyst",  analyst_node)
    graph.add_node("advisor",  advisor_node)
    graph.add_node("coach",    coach_node)
    graph.add_node("summary",  summary_node)
    graph.set_entry_point("analyst")
    graph.add_edge("analyst", "advisor")
    graph.add_edge("advisor", "coach")
    graph.add_edge("coach",   "summary")
    graph.add_edge("summary", END)
    return graph.compile()


async def stream_advice(expenses: list, budgets: dict) -> AsyncGenerator[dict, None]:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        yield {"agent": "error", "output": "GROQ_API_KEY not set in .env file."}
        return

    llm = ChatGroq(model="llama-3.1-8b-instant", api_key=api_key, temperature=0.7)

    today = datetime.date.today()
    current_month = today.strftime("%Y-%m")

    cat_totals = defaultdict(float)
    monthly_totals = defaultdict(float)
    for e in expenses:
        cat_totals[e["category"]] += e["amount"]
        monthly_totals[e["date"][:7]] += e["amount"]

    this_month = {e["category"]: 0.0 for e in expenses}
    for e in expenses:
        if e["date"].startswith(current_month):
            this_month[e["category"]] = this_month.get(e["category"], 0) + e["amount"]

    expenses_summary = (
        f"Total all-time: PKR {sum(cat_totals.values()):,.0f}\n"
        f"Transactions: {len(expenses)}\n"
        f"By category: {dict(cat_totals)}\n"
        f"Monthly totals: {dict(monthly_totals)}\n"
        f"This month: {this_month}\n"
        f"Recent expenses: {expenses[:5]}"
    )
    budget_info = f"Budget limits: {budgets}\nThis month spending: {this_month}"

    state = AdvisorState(
        expenses_summary=expenses_summary,
        budget_info=budget_info,
        analyst_output="", advisor_output="",
        coach_output="", final_advice="",
    )

    key_map = {
        "analyst": ("Data Analyst Agent",   "analyst_output"),
        "advisor": ("Budget Advisor Agent", "advisor_output"),
        "coach":   ("Savings Coach Agent",  "coach_output"),
        "summary": ("Financial Summary Agent", "final_advice"),
    }

    app = _build_graph(llm)
    async for event in app.astream(state):
        for node, node_state in event.items():
            if node in key_map:
                label, key = key_map[node]
                yield {"agent": label, "output": node_state.get(key, "")}

    yield {"agent": "done", "output": ""}
