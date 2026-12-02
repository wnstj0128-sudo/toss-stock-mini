from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Iterable, List, Optional


def to_decimal(value: Any) -> Optional[Decimal]:
    if value is None:
        return None
    try:
        return Decimal(str(value).replace(",", ""))
    except (InvalidOperation, ValueError):
        return None


def unwrap_items(payload: Any, candidates: Iterable[str]) -> List[Dict[str, Any]]:
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        for key in candidates:
            value = payload.get(key)
            if isinstance(value, list):
                return [x for x in value if isinstance(x, dict)]
    return []


def extract_candles(payload: Any) -> List[Dict[str, Any]]:
    return unwrap_items(payload, ["candles", "items", "data", "result"])


def close_of(candle: Dict[str, Any]) -> Optional[Decimal]:
    for key in ["close", "closePrice", "closingPrice", "lastPrice", "price"]:
        if key in candle:
            return to_decimal(candle.get(key))
    return None


def sma(values: List[Decimal], n: int) -> Optional[Decimal]:
    if len(values) < n:
        return None
    subset = values[-n:]
    return sum(subset) / Decimal(n)


def rsi(values: List[Decimal], period: int = 14) -> Optional[Decimal]:
    if len(values) <= period:
        return None
    gains: List[Decimal] = []
    losses: List[Decimal] = []
    for i in range(1, len(values)):
        diff = values[i] - values[i - 1]
        if diff >= 0:
            gains.append(diff)
            losses.append(Decimal("0"))
        else:
            gains.append(Decimal("0"))
            losses.append(-diff)
    recent_gains = gains[-period:]
    recent_losses = losses[-period:]
    avg_gain = sum(recent_gains) / Decimal(period)
    avg_loss = sum(recent_losses) / Decimal(period)
    if avg_loss == 0:
        return Decimal("100")
    rs = avg_gain / avg_loss
    return Decimal("100") - (Decimal("100") / (Decimal("1") + rs))


def analyze_candles(symbol: str, candle_payload: Any) -> Dict[str, Any]:
    candles = extract_candles(candle_payload)
    # API가 최신순으로 줄 수도 있으므로 timestamp가 있으면 정렬 시도
    candles = sorted(candles, key=lambda x: str(x.get("timestamp") or x.get("date") or ""))
    closes = [c for c in (close_of(c) for c in candles) if c is not None]

    last = closes[-1] if closes else None
    ma5 = sma(closes, 5)
    ma20 = sma(closes, 20)
    ma60 = sma(closes, 60)
    rsi14 = rsi(closes, 14)

    score = 0
    reasons: List[str] = []
    if last is not None and ma20 is not None:
        if last > ma20:
            score += 1
            reasons.append("현재가가 20일선 위")
        else:
            score -= 1
            reasons.append("현재가가 20일선 아래")
    if ma5 is not None and ma20 is not None:
        if ma5 > ma20:
            score += 1
            reasons.append("5일선이 20일선 위")
        else:
            score -= 1
            reasons.append("5일선이 20일선 아래")
    if rsi14 is not None:
        if rsi14 < 30:
            score += 1
            reasons.append("RSI 30 미만: 단기 과매도")
        elif rsi14 > 70:
            score -= 1
            reasons.append("RSI 70 초과: 단기 과열")
        else:
            reasons.append("RSI 중립권")

    if score >= 2:
        signal = "관심"
    elif score <= -2:
        signal = "주의"
    else:
        signal = "중립"

    def fmt(x: Optional[Decimal]) -> Optional[str]:
        return None if x is None else format(x.quantize(Decimal("0.01")), "f")

    return {
        "symbol": symbol.upper(),
        "signal": signal,
        "score": score,
        "last_close": fmt(last),
        "ma5": fmt(ma5),
        "ma20": fmt(ma20),
        "ma60": fmt(ma60),
        "rsi14": fmt(rsi14),
        "reasons": reasons,
        "candle_count": len(closes),
    }
