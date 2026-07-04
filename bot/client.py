"""Binance Futures Testnet REST API client."""

import hashlib
import hmac
import logging
import os
import time
from typing import Any
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

from bot.exceptions import APIError, ConfigurationError, NetworkError

load_dotenv()

logger = logging.getLogger("trading_bot.client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_RECV_WINDOW = 10_000
REQUEST_TIMEOUT = 30


class BinanceFuturesClient:
    """Thin wrapper around Binance USDT-M Futures Testnet REST API."""

    def __init__(
        self,
        api_key: str | None = None,
        api_secret: str | None = None,
        base_url: str = TESTNET_BASE_URL,
    ):
        self.api_key = api_key or os.getenv("BINANCE_API_KEY", "").strip()
        self.api_secret = api_secret or os.getenv("BINANCE_API_SECRET", "").strip()
        self.base_url = base_url.rstrip("/")

        if not self.api_key or not self.api_secret:
            raise ConfigurationError(
                "Missing API credentials. Set BINANCE_API_KEY and BINANCE_API_SECRET "
                "in a .env file or pass them to BinanceFuturesClient."
            )

        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def _sign(self, params: dict[str, Any]) -> dict[str, Any]:
        signed = {**params, "timestamp": int(time.time() * 1000), "recvWindow": DEFAULT_RECV_WINDOW}
        query = urlencode(signed)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed["signature"] = signature
        return signed

    def _request(self, method: str, endpoint: str, params: dict[str, Any] | None = None) -> dict:
        params = params or {}
        url = f"{self.base_url}{endpoint}"

        if method in {"POST", "DELETE", "PUT"}:
            signed_params = self._sign(params)
            logger.info("API %s %s | params=%s", method, endpoint, self._safe_params(signed_params))
            try:
                response = self.session.request(
                    method=method,
                    url=url,
                    params=signed_params,
                    timeout=REQUEST_TIMEOUT,
                )
            except requests.Timeout as exc:
                logger.error("Request timeout: %s %s", method, endpoint)
                raise NetworkError(f"Request timed out after {REQUEST_TIMEOUT}s") from exc
            except requests.ConnectionError as exc:
                logger.error("Connection error: %s %s", method, endpoint)
                raise NetworkError("Failed to connect to Binance Testnet. Check your network.") from exc
            except requests.RequestException as exc:
                logger.error("Request failed: %s", exc)
                raise NetworkError(f"Network request failed: {exc}") from exc
        else:
            logger.info("API %s %s | params=%s", method, endpoint, params)
            try:
                response = self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    timeout=REQUEST_TIMEOUT,
                )
            except requests.Timeout as exc:
                raise NetworkError(f"Request timed out after {REQUEST_TIMEOUT}s") from exc
            except requests.ConnectionError as exc:
                raise NetworkError("Failed to connect to Binance Testnet. Check your network.") from exc
            except requests.RequestException as exc:
                raise NetworkError(f"Network request failed: {exc}") from exc

        return self._handle_response(response, endpoint)

    @staticmethod
    def _safe_params(params: dict[str, Any]) -> dict[str, Any]:
        """Redact signature for logs."""
        return {k: ("***" if k == "signature" else v) for k, v in params.items()}

    def _handle_response(self, response: requests.Response, endpoint: str) -> dict:
        try:
            body = response.json()
        except ValueError:
            logger.error("Non-JSON response from %s: status=%s", endpoint, response.status_code)
            raise APIError(
                f"Unexpected response from API (status {response.status_code})",
                status_code=response.status_code,
            )

        if response.status_code >= 400 or (isinstance(body, dict) and body.get("code", 0) < 0):
            code = body.get("code") if isinstance(body, dict) else None
            msg = body.get("msg", str(body)) if isinstance(body, dict) else str(body)
            logger.error(
                "API error on %s | status=%s code=%s msg=%s",
                endpoint,
                response.status_code,
                code,
                msg,
            )
            raise APIError(msg, status_code=response.status_code, code=code)

        logger.info("API response from %s | %s", endpoint, body)
        return body

    def ping(self) -> dict:
        """Test connectivity to the testnet."""
        return self._request("GET", "/fapi/v1/ping")

    def get_exchange_info(self, symbol: str | None = None) -> dict:
        params = {"symbol": symbol} if symbol else {}
        return self._request("GET", "/fapi/v1/exchangeInfo", params)

    def place_order(self, params: dict[str, Any]) -> dict:
        """Place a new order via POST /fapi/v1/order."""
        return self._request("POST", "/fapi/v1/order", params)
