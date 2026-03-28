"""
client.py
---------
Low-level Binance Futures REST API wrapper.

Responsibilities:
  - HMAC-SHA256 signature generation
  - Authenticated & unauthenticated requests
  - Timeout + retry on network errors
  - HTTP error → BinanceAPIError mapping
  - Logging every outbound request and inbound response
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time
import urllib.parse
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

from .logging_config import logger

# ── Load credentials ─────────────────────────────────────────────────────────
# Resolve .env relative to this file's parent directory (trading_bot/)
_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_ENV_FILE)

TESTNET_BASE_URL = os.getenv(
    "BINANCE_BASE_URL", "https://testnet.binancefuture.com"
)

# ── Timeouts / retries ───────────────────────────────────────────────────────
REQUEST_TIMEOUT = 10  # seconds
MAX_RETRIES = 3
RETRY_BACKOFF = 1.5   # seconds between retries


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx status or a JSON error body."""

    def __init__(self, status_code: int, error_code: int, message: str):
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        super().__init__(f"[HTTP {status_code}] code={error_code} — {message}")


class BinanceFuturesClient:
    """Thin wrapper around the Binance USDT-M Futures REST API."""

    def __init__(
        self,
        api_key: str | None = None,
        api_secret: str | None = None,
        base_url: str | None = None,
    ):
        # Read lazily so load_dotenv() above has already populated os.environ
        api_key = api_key or os.getenv("BINANCE_API_KEY", "")
        api_secret = api_secret or os.getenv("BINANCE_API_SECRET", "")
        base_url = base_url or os.getenv("BINANCE_BASE_URL", TESTNET_BASE_URL)

        if not api_key or not api_secret:
            raise EnvironmentError(
                "BINANCE_API_KEY and BINANCE_API_SECRET must be set in the "
                "environment or .env file."
            )
        self._api_key = api_key
        self._api_secret = api_secret
        self._base_url = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": self._api_key})

    # ── Private helpers ───────────────────────────────────────────────────────

    def _sign(self, params: dict) -> dict:
        """Append a timestamp and HMAC-SHA256 signature to *params*."""
        params["timestamp"] = int(time.time() * 1000)
        query = urllib.parse.urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict | None = None,
        signed: bool = False,
    ) -> Any:
        """
        Execute an HTTP request with logging, optional signing, and retries.
        Returns the decoded JSON payload.
        Raises BinanceAPIError on API errors, requests.RequestException on network
        failures.
        """
        url = f"{self._base_url}{endpoint}"
        params = params or {}

        if signed:
            params = self._sign(params)

        logger.debug(
            "REQUEST  method=%s url=%s params=%s",
            method.upper(),
            url,
            {k: v for k, v in params.items() if k != "signature"},
        )

        last_exc: Exception | None = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                resp = self._session.request(
                    method,
                    url,
                    params=params if method.upper() == "GET" else None,
                    data=params if method.upper() != "GET" else None,
                    timeout=REQUEST_TIMEOUT,
                )
                logger.debug(
                    "RESPONSE status=%s body=%s", resp.status_code, resp.text[:500]
                )

                # Parse JSON body
                try:
                    data = resp.json()
                except ValueError:
                    data = {"msg": resp.text, "code": -1}

                # Check for Binance application-level error
                if isinstance(data, dict) and "code" in data and data["code"] < 0:
                    error_code = data.get("code", -1)
                    message = data.get("msg", "Unknown error")
                    logger.error(
                        "API error code=%s message=%s", error_code, message
                    )
                    raise BinanceAPIError(resp.status_code, error_code, message)

                # HTTP-level errors (5xx, unexpected 4xx)
                resp.raise_for_status()

                return data

            except BinanceAPIError:
                raise  # don't retry on intentional API errors
            except requests.exceptions.Timeout as exc:
                logger.warning("Attempt %d/%d timed out: %s", attempt, MAX_RETRIES, exc)
                last_exc = exc
            except requests.exceptions.ConnectionError as exc:
                logger.warning(
                    "Attempt %d/%d connection error: %s", attempt, MAX_RETRIES, exc
                )
                last_exc = exc
            except requests.exceptions.RequestException as exc:
                logger.error("Request failed (attempt %d/%d): %s", attempt, MAX_RETRIES, exc)
                last_exc = exc
                break  # non-retryable

            if attempt < MAX_RETRIES:
                time.sleep(RETRY_BACKOFF * attempt)

        raise last_exc  # type: ignore[misc]

    # ── Public API ────────────────────────────────────────────────────────────

    def get_exchange_info(self) -> dict:
        """Fetch exchange metadata (no authentication required)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def new_order(self, **params) -> dict:
        """
        POST /fapi/v1/order  — place a new futures order.
        All key/value pairs in *params* are forwarded to the API.
        """
        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def new_algo_order(self, **params) -> dict:
        """
        POST /fapi/v1/algo/order  — place a new algorithmic order (STOP, TRAILING_STOP_MARKET, etc).
        All key/value pairs in *params* are forwarded to the API.
        """
        return self._request("POST", "/fapi/v1/algo/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> dict:
        """GET /fapi/v1/order — query a specific order."""
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """DELETE /fapi/v1/order — cancel an open order."""
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def get_account_balance(self) -> list:
        """GET /fapi/v2/balance — fetch all asset balances."""
        return self._request("GET", "/fapi/v2/balance", signed=True)
