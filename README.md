---
title: ExpenseAI
emoji: 💸
colorFrom: red
colorTo: gray
sdk: docker
pinned: false
app_port: 7860
---

# ExpenseAI — AI-Powered Expense Tracker

An intelligent expense tracker with 6 AI/ML models built for a semester project.

## AI Models Used
- **DistilBERT** (fine-tuned) — Auto-categorizes expense descriptions
- **Isolation Forest** — Detects anomalous spending
- **LSTM Neural Network** — Forecasts next month's spending
- **Polynomial Ridge Regression** — Fallback forecasting model
- **K-Means Clustering** — Detects spending persona
- **LangGraph Multi-Agent** — 4-agent financial advisor (Groq/LLaMA 3.1)

## Features
- SMS OTP phone verification (Twilio)
- JWT authentication with per-user data isolation
- Budget limits with progress tracking
- Smart insights & month-over-month analysis
- Natural language expense queries
- CSV export

## Environment Variables Required
Set these in your Space settings:
- `GROQ_API_KEY`
- `TWILIO_ACCOUNT_SID`
- `TWILIO_AUTH_TOKEN`
- `TWILIO_VERIFY_SID`
- `SECRET_KEY`
