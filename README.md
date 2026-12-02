# Toss Stock Mini Analyzer

토스증권 Open API를 이용한 **읽기 전용** 미니 주식 분석 예제입니다.

기능:

- `/api/prices`: 현재가 조회
- `/api/candles`: 일봉/1분봉 캔들 조회
- `/api/analyze`: 캔들 기반 MA5, MA20, MA60, RSI14 계산
- `/api/accounts`: 계좌 목록 조회
- `/api/holdings`: 보유종목 조회, `TOSSINVEST_ACCOUNT` 필요

> 주문 생성/정정/취소 API는 일부러 넣지 않았습니다. 실제 자금이 움직일 수 있기 때문입니다.

## 1. 설치

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

`.env`에 토스증권 Open API 키를 넣으세요.

```env
TOSSINVEST_CLIENT_ID=
TOSSINVEST_CLIENT_SECRET=
TOSSINVEST_ACCOUNT=
```

`TOSSINVEST_ACCOUNT`는 보유종목 조회까지 쓸 때만 필요합니다.

## 2. 실행

```bash
uvicorn main:app --reload --port 8000
```

브라우저에서 실행:

```text
http://localhost:8000
```

## 3. API 사용 예시

```bash
curl "http://localhost:8000/api/prices?symbols=005930,AAPL"
curl "http://localhost:8000/api/analyze?symbols=005930,AAPL&interval=1d&count=60"
curl "http://localhost:8000/api/accounts"
curl "http://localhost:8000/api/holdings"
```

## 4. 신호 계산 방식

단순 참고용 규칙입니다.

- 현재가 > MA20: +1
- MA5 > MA20: +1
- RSI14 < 30: +1
- 현재가 < MA20: -1
- MA5 < MA20: -1
- RSI14 > 70: -1

점수 기준:

- 2 이상: 관심
- -2 이하: 주의
- 그 외: 중립

투자 판단용 모델이 아니라 API 연동 구조 예제입니다.
