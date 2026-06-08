from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import httpx
from bs4 import BeautifulSoup
import yfinance as yf

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "pl-PL,pl;q=0.9",
}


def parse_float(text: str):
    if not text:
        return None
    cleaned = text.strip().replace(" ", "").replace("\xa0", "").replace("%", "").replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


async def resolve_yahoo_ticker(symbol: str) -> str:
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={symbol}&lang=pl&region=PL&quotesCount=5"
    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=10) as client:
        r = await client.get(url)
    if r.status_code != 200:
        return symbol
    quotes = r.json().get("quotes", [])
    wse = [q for q in quotes if q.get("exchange") == "WSE"]
    if wse:
        return wse[0]["symbol"].replace(".WA", "")
    return symbol


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metrics")
async def metrics(symbol: str):
    symbol = symbol.upper()
    url = f"https://www.bankier.pl/inwestowanie/profile/quote.html?symbol={symbol}"

    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=15) as client:
        r = await client.get(url)

    soup = BeautifulSoup(r.text, "html.parser")

    raw = {}
    for table in soup.find_all("table"):
        for row in table.find_all("tr"):
            cells = row.find_all(["td", "th"])
            if len(cells) >= 2:
                first_span = cells[0].find("span")
                label = first_span.get_text(strip=True) if first_span else cells[0].get_text(strip=True)
                value = cells[1].get_text(strip=True)
                if label and value:
                    raw[label] = value

    return {
        "symbol": symbol,
        "pe": parse_float(raw.get("C / Z") or raw.get("C/Z")),
        "pbv": parse_float(raw.get("C / WK") or raw.get("C/WK")),
        "roe": parse_float(raw.get("ROE")),
        "net_margin": parse_float(raw.get("Marża netto")),
        "dividend_yield": parse_float(raw.get("Stopa dywid.") or raw.get("Stopa dywidendy")),
        "ev_ebitda": None,
        "debt_ratio": None,
        "current_ratio": None,
        "quick_ratio": None,
        "receivables_to_liabilities": None,
        "golden_rule": None,
        "silver_rule": None,
        "_raw": raw,
    }


@app.get("/search")
async def search(q: str):
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={q}&lang=pl&region=PL&quotesCount=5"
    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=10) as client:
        r = await client.get(url)
    if r.status_code != 200:
        raise HTTPException(status_code=502, detail="Błąd Yahoo Search")
    quotes = r.json().get("quotes", [])
    wse = [q for q in quotes if q.get("exchange") == "WSE"]
    return {
        "results": [
            {
                "symbol_bankier": q.get("shortname", ""),
                "symbol_yahoo": q.get("symbol", ""),
                "name": q.get("longname", q.get("shortname", "")),
            }
            for q in wse
        ]
    }


@app.get("/history")
async def history(symbol: str, days: int = 30):
    symbol = symbol.upper()
    yahoo_ticker = await resolve_yahoo_ticker(symbol)

    ticker = yf.Ticker(f"{yahoo_ticker}.WA")
    hist = ticker.history(period=f"{days}d")

    if hist.empty:
        raise HTTPException(status_code=404, detail=f"Brak danych dla {symbol}")

    data = [
        {
            "date": str(index.date()),
            "open": round(row["Open"], 2),
            "high": round(row["High"], 2),
            "low": round(row["Low"], 2),
            "close": round(row["Close"], 2),
            "volume": int(row["Volume"]),
        }
        for index, row in hist.iterrows()
    ]

    info = ticker.fast_info

    return {
        "symbol": symbol,
        "yahoo_ticker": yahoo_ticker,
        "current_price": round(info.last_price, 2) if info.last_price else None,
        "week_high_52": round(info.year_high, 2) if info.year_high else None,
        "week_low_52": round(info.year_low, 2) if info.year_low else None,
        "history": data,
    }