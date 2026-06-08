from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import httpx
from bs4 import BeautifulSoup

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