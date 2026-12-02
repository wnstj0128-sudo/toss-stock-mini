import os
import time
from typing import Any, Dict, List, Optional

import requests
from dotenv import load_dotenv

load_dotenv()


class TossInvestError(RuntimeError):
    pass


class TossInvestClient:
    """Small read-only Toss Securities Open API client.

    Uses OAuth2 Client Credentials Grant.
    Account-scoped endpoints require X-Tossinvest-Account.
    """

    def __init__(self) -> None:
        self.base_url = os.getenv("TOSSINVEST_API_BASE_URL", "https://openapi.tossinvest.com").rstrip("/")
        self.client_id = os.getenv("TOSSINVEST_CLIENT_ID")
        self.client_secret = os.getenv("TOSSINVEST_CLIENT_SECRET")
        self.account_seq = os.getenv("TOSSINVEST_ACCOUNT")
        self._access_token: Optional[str] = None
        self._expires_at: float = 0

        if not self.client_id or not self.client_secret:
            raise TossInvestError(
                "TOSSINVEST_CLIENT_ID / TOSSINVEST_CLIENT_SECRET 환경변수를 설정하세요."
            )

    def _request_token(self) -> str:
        res = requests.post(
            f"{self.base_url}/oauth2/token",
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=15,
        )
        if not res.ok:
            raise TossInvestError(f"토큰 발급 실패: HTTP {res.status_code} {res.text[:500]}")

        data = res.json()
        token = data.get("access_token")
        expires_in = int(data.get("expires_in", 3600))
        if not token:
            raise TossInvestError(f"토큰 응답에 access_token이 없습니다: {data}")

        # 만료 60초 전에 재발급
        self._access_token = token
        self._expires_at = time.time() + max(60, expires_in - 60)
        return token

    def token(self) -> str:
        if self._access_token and time.time() < self._expires_at:
            return self._access_token
        return self._request_token()

    def _get(
        self,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        account_required: bool = False,
    ) -> Any:
        headers = {"Authorization": f"Bearer {self.token()}"}
        if account_required:
            if not self.account_seq:
                raise TossInvestError("이 API는 TOSSINVEST_ACCOUNT 환경변수가 필요합니다.")
            headers["X-Tossinvest-Account"] = self.account_seq

        res = requests.get(f"{self.base_url}{path}", params=params, headers=headers, timeout=15)

        # 토큰 만료/무효 시 1회 재시도
        if res.status_code == 401:
            self._access_token = None
            headers["Authorization"] = f"Bearer {self.token()}"
            res = requests.get(f"{self.base_url}{path}", params=params, headers=headers, timeout=15)

        if not res.ok:
            raise TossInvestError(f"GET {path} 실패: HTTP {res.status_code} {res.text[:500]}")

        body = res.json()
        # 공식 응답 envelope가 {"result": ...} 형태인 경우를 우선 처리
        return body.get("result", body)

    def prices(self, symbols: List[str]) -> Any:
        symbols = [s.strip().upper() for s in symbols if s.strip()]
        if not symbols:
            raise TossInvestError("조회할 심볼이 없습니다.")
        return self._get("/api/v1/prices", {"symbols": ",".join(symbols)})

    def candles(self, symbol: str, interval: str = "1d", count: int = 60, before: Optional[str] = None) -> Any:
        params: Dict[str, Any] = {
            "symbol": symbol.strip().upper(),
            "interval": interval,
            "count": count,
        }
        if before:
            params["before"] = before
        return self._get("/api/v1/candles", params)

    def accounts(self) -> Any:
        return self._get("/api/v1/accounts")

    def holdings(self, symbol: Optional[str] = None) -> Any:
        params = {"symbol": symbol.strip().upper()} if symbol else None
        return self._get("/api/v1/holdings", params=params, account_required=True)
