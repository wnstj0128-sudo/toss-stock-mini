from typing import List

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from analyzer import analyze_candles
from toss_client import TossInvestClient, TossInvestError

app = FastAPI(title="Toss Stock Mini Analyzer", version="0.1.0")
app.mount("/static", StaticFiles(directory="static"), name="static")


def split_symbols(symbols: str) -> List[str]:
    return [s.strip().upper() for s in symbols.split(",") if s.strip()]


@app.get("/")
def index():
    return FileResponse("static/index.html")


@app.get("/api/prices")
def prices(symbols: str = Query("005930,AAPL", description="comma-separated symbols")):
    try:
        client = TossInvestClient()
        return {"ok": True, "data": client.prices(split_symbols(symbols))}
    except TossInvestError as e:
        return {"ok": False, "error": str(e)}


@app.get("/api/candles")
def candles(
    symbol: str = Query("005930"),
    interval: str = Query("1d", pattern="^(1d|1m)$"),
    count: int = Query(60, ge=5, le=200),
):
    try:
        client = TossInvestClient()
        return {"ok": True, "data": client.candles(symbol, interval=interval, count=count)}
    except TossInvestError as e:
        return {"ok": False, "error": str(e)}


@app.get("/api/analyze")
def analyze(
    symbols: str = Query("005930,AAPL"),
    interval: str = Query("1d", pattern="^(1d|1m)$"),
    count: int = Query(60, ge=20, le=200),
):
    try:
        client = TossInvestClient()
        rows = []
        for symbol in split_symbols(symbols):
            payload = client.candles(symbol, interval=interval, count=count)
            rows.append(analyze_candles(symbol, payload))
        return {"ok": True, "data": rows}
    except TossInvestError as e:
        return {"ok": False, "error": str(e)}


@app.get("/api/accounts")
def accounts():
    try:
        client = TossInvestClient()
        return {"ok": True, "data": client.accounts()}
    except TossInvestError as e:
        return {"ok": False, "error": str(e)}


@app.get("/api/holdings")
def holdings(symbol: str | None = None):
    try:
        client = TossInvestClient()
        return {"ok": True, "data": client.holdings(symbol)}
    except TossInvestError as e:
        return {"ok": False, "error": str(e)}
