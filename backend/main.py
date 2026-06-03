from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from database import (
    init_db, add_expense, get_all_expenses, delete_expense,
    get_summary, get_monthly_spending, get_budgets, set_budget,
    get_current_month_spending, get_all_expenses_csv, get_amounts_by_category,
    create_user, get_user_by_username, get_user_by_email,
    save_pending, get_pending, delete_pending, get_user_by_phone
)
from sms import send_otp, check_otp
from model import predict_category
from anomaly import check_anomaly, scan_all_anomalies, retrain_category
from auth import hash_password, verify_password, create_token, get_current_user
from insights import generate_insights
from forecast import forecast_next_month
from clustering import get_spending_persona
from nlquery import parse_query
from advisor import stream_advice
from jose import jwt, JWTError
from sse_starlette.sse import EventSourceResponse
import json

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

init_db()


# ── Schemas ───────────────────────────────────────────────────

class RegisterIn(BaseModel):
    username: str
    email: str
    password: str

class LoginIn(BaseModel):
    username: str
    password: str

class ExpenseIn(BaseModel):
    description: str
    amount: float
    date: str
    category: str = ""

class BudgetIn(BaseModel):
    category: str
    amount: float

class SendOTPIn(BaseModel):
    username: str
    email: str
    password: str
    phone: str

class VerifyOTPIn(BaseModel):
    phone: str
    code: str


# ── Static / Frontend ─────────────────────────────────────────

@app.get("/")
def serve_frontend():
    return FileResponse(FRONTEND_DIR / "index.html")


# ── Auth endpoints ────────────────────────────────────────────

@app.post("/register")
def register(data: RegisterIn):
    """Legacy register without phone — kept for backward compatibility."""
    if len(data.username) < 3:
        raise HTTPException(status_code=400, detail="Username must be at least 3 characters")
    if len(data.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    if get_user_by_username(data.username):
        raise HTTPException(status_code=400, detail="Username already taken")
    if get_user_by_email(data.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    user = create_user(data.username, data.email, hash_password(data.password))
    token = create_token(user["id"], user["username"])
    return {"token": token, "username": user["username"]}


@app.post("/send-otp")
def send_otp_endpoint(data: SendOTPIn):
    if len(data.username) < 3:
        raise HTTPException(status_code=400, detail="Username must be at least 3 characters")
    if len(data.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    if get_user_by_username(data.username):
        raise HTTPException(status_code=400, detail="Username already taken")
    if get_user_by_email(data.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if get_user_by_phone(data.phone):
        raise HTTPException(status_code=400, detail="Phone number already registered")

    save_pending(data.username, data.email, data.phone, hash_password(data.password))

    result = send_otp(data.phone)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=f"SMS failed: {result.get('error', 'Unknown error')}")

    return {"message": f"OTP sent to {data.phone}"}


@app.post("/verify-otp")
def verify_otp_endpoint(data: VerifyOTPIn):
    result = check_otp(data.phone, data.code)
    if not result["success"]:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP code")

    pending = get_pending(data.phone)
    if not pending:
        raise HTTPException(status_code=400, detail="Registration session expired. Please start again.")

    user = create_user(pending["username"], pending["email"], pending["hashed_password"], data.phone)
    if not user:
        raise HTTPException(status_code=400, detail="Account creation failed. Username or email may already exist.")

    delete_pending(data.phone)
    token = create_token(user["id"], user["username"])
    return {"token": token, "username": user["username"]}


@app.post("/login")
def login(data: LoginIn):
    user = get_user_by_username(data.username)
    if not user or not verify_password(data.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_token(user["id"], user["username"])
    return {"token": token, "username": user["username"]}


# ── Protected endpoints ───────────────────────────────────────

@app.post("/expenses")
def create_expense(expense: ExpenseIn, user=Depends(get_current_user)):
    uid = user["id"]
    category = expense.category if expense.category else predict_category(expense.description)
    saved = add_expense(expense.description, expense.amount, category, expense.date, uid)
    amounts = get_amounts_by_category(category, uid)
    retrain_category(category, amounts)
    anomaly = check_anomaly(category, expense.amount, amounts)
    return {**saved, **anomaly}


@app.get("/expenses")
def list_expenses(user=Depends(get_current_user)):
    return get_all_expenses(user["id"])


@app.delete("/expenses/{expense_id}")
def remove_expense(expense_id: int, user=Depends(get_current_user)):
    delete_expense(expense_id, user["id"])
    return {"ok": True}


@app.get("/expenses/export")
def export_csv(token: str = Query(...)):
    try:
        from auth import SECRET_KEY, ALGORITHM
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    csv = get_all_expenses_csv(user_id)
    return Response(content=csv, media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=expenses.csv"})


@app.get("/summary")
def summary(user=Depends(get_current_user)):
    return get_summary(user["id"])


@app.get("/monthly")
def monthly(user=Depends(get_current_user)):
    return get_monthly_spending(user["id"])


@app.get("/budgets")
def budgets(user=Depends(get_current_user)):
    limits = get_budgets(user["id"])
    spent = get_current_month_spending(user["id"])
    return {"limits": limits, "spent": spent}


@app.post("/budgets")
def save_budget(b: BudgetIn, user=Depends(get_current_user)):
    set_budget(b.category, b.amount, user["id"])
    return {"ok": True}


@app.post("/predict")
def predict(payload: dict, user=Depends(get_current_user)):
    desc = payload.get("description", "")
    if not desc:
        raise HTTPException(status_code=400, detail="description required")
    return {"category": predict_category(desc)}


@app.get("/anomalies")
def anomalies(user=Depends(get_current_user)):
    expenses = get_all_expenses(user["id"])
    return scan_all_anomalies(expenses)


@app.get("/insights")
def insights(user=Depends(get_current_user)):
    expenses = get_all_expenses(user["id"])
    budgets = get_budgets(user["id"])
    return generate_insights(expenses, budgets)


@app.get("/forecast")
def forecast(user=Depends(get_current_user)):
    expenses = get_all_expenses(user["id"])
    return forecast_next_month(expenses)


@app.get("/persona")
def persona(user=Depends(get_current_user)):
    expenses = get_all_expenses(user["id"])
    return get_spending_persona(expenses)


@app.post("/query")
def nl_query(payload: dict, user=Depends(get_current_user)):
    q = payload.get("query", "").strip()
    if not q:
        raise HTTPException(status_code=400, detail="query required")
    expenses = get_all_expenses(user["id"])
    return parse_query(q, expenses)


@app.get("/advice")
async def advice(user=Depends(get_current_user)):
    expenses = get_all_expenses(user["id"])
    budgets  = get_budgets(user["id"])

    async def generator():
        async for event in stream_advice(expenses, budgets):
            yield {"data": json.dumps(event)}

    return EventSourceResponse(generator())


app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
