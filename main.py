from fastapi import FastAPI

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/metrics")
def metrics(symbol: str):
    # Na razie zwracamy dane testowe — backend działa
    return {
        "symbol": symbol,
        "pe": 12.5,
        "ev_ebitda": 8.3,
        "debt_ratio": 0.22,
        "receivables_to_liabilities": 0.35,
        "golden_rule": True,
        "silver_rule": False
    } 
