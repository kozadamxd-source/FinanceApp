from fastapi import FastAPI
import requests
from bs4 import BeautifulSoup

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

def get_bankier_metrics(symbol: str):
    url = f"https://www.bankier.pl/gielda/notowania/akcje/{symbol}/wskazniki"
    headers = {"User-Agent": "Mozilla/5.0"}

    r = requests.get(url, headers=headers)
    soup = BeautifulSoup(r.text, "html.parser")

    data = {}

    # Pobieramy wszystkie wiersze tabeli
    rows = soup.select("table.table-bordered tr")

    for row in rows:
        cols = row.find_all("td")
        if len(cols) == 2:
            key = cols[0].get_text(strip=True)
            val = cols[1].get_text(strip=True)
            data[key] = val

    return data

@app.get("/metrics")
def metrics(symbol: str):
    try:
        raw = get_bankier_metrics(symbol)

        return {
            "symbol": symbol,
            "pe": raw.get("C/Z", None),
            "ev_ebitda": raw.get("EV/EBITDA", None),
            "debt_ratio": raw.get("Wskaźnik ogólnego zadłużenia", None),
            "current_ratio": raw.get("Wskaźnik płynności bieżącej", None),
            "quick_ratio": raw.get("Wskaźnik płynności szybkiej", None),
            "receivables_to_liabilities": raw.get("Należności / Zobowiązania", None),
            "golden_rule": raw.get("Złota reguła bilansowa", None),
            "silver_rule": raw.get("Srebrna reguła bilansowa", None)
        }

    except Exception as e:
        return {"error": str(e)}
