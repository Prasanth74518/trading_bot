"""Order placement logic and result models."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from bot.client import BinanceFuturesClient
from bot.exceptions import ValidationError


@dataclass
class OrderRequest:
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal | None = None
    stop_price: Decimal | None = None

    def summary(self) -> dict[str, str]:
        data = {
            "Symbol": self.symbol,
            "Side": self.side,
            "Type": self.order_type,
            "Quantity": str(self.quantity),
        }
        if self.price is not None:
            data["Price"] = str(self.price)
        if self.stop_price is not None:
            data["Stop Price"] = str(self.stop_price)
        return data


@dataclass
class OrderResult:
    success: bool
    order_id: int | None = None
    status: str | None = None
    executed_qty: str | None = None
    avg_price: str | None = None
    raw_response: dict[str, Any] | None = None
    error_message: str | None = None

    @classmethod
    def from_api_response(cls, response: dict[str, Any]) -> "OrderResult":
        return cls(
            success=True,
            order_id=response.get("orderId"),
            status=response.get("status"),
            executed_qty=response.get("executedQty") or response.get("cumQty"),
            avg_price=response.get("avgPrice"),
            raw_response=response,
        )

    @classmethod
    def failure(cls, message: str) -> "OrderResult":
        return cls(success=False, error_message=message)

    def details(self) -> dict[str, str]:
        if not self.success:
            return {"Error": self.error_message or "Unknown error"}
        return {
            k: v
            for k, v in {
                "Order ID": str(self.order_id) if self.order_id is not None else None,
                "Status": self.status,
                "Executed Qty": self.executed_qty,
                "Avg Price": self.avg_price if self.avg_price and self.avg_price != "0.00" else None,
            }.items()
            if v
        }


def _format_decimal(value: Decimal) -> str:
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def _build_api_params(request: OrderRequest) -> dict[str, Any]:
    params: dict[str, Any] = {
        "symbol": request.symbol,
        "side": request.side,
        "quantity": _format_decimal(request.quantity),
    }

    if request.order_type == "MARKET":
        params["type"] = "MARKET"
    elif request.order_type == "LIMIT":
        params["type"] = "LIMIT"
        params["timeInForce"] = "GTC"
        params["price"] = _format_decimal(request.price)  # type: ignore[arg-type]
    elif request.order_type == "STOP_LIMIT":
        params["type"] = "STOP"
        params["timeInForce"] = "GTC"
        params["price"] = _format_decimal(request.price)  # type: ignore[arg-type]
        params["stopPrice"] = _format_decimal(request.stop_price)  # type: ignore[arg-type]
    else:
        raise ValidationError(f"Unsupported order type: {request.order_type}")

    return params


def place_market_order(client: BinanceFuturesClient, request: OrderRequest) -> OrderResult:
    request.order_type = "MARKET"
    response = client.place_order(_build_api_params(request))
    return OrderResult.from_api_response(response)


def place_limit_order(client: BinanceFuturesClient, request: OrderRequest) -> OrderResult:
    request.order_type = "LIMIT"
    if request.price is None:
        raise ValidationError("Price is required for LIMIT orders.")
    response = client.place_order(_build_api_params(request))
    return OrderResult.from_api_response(response)


def place_stop_limit_order(client: BinanceFuturesClient, request: OrderRequest) -> OrderResult:
    request.order_type = "STOP_LIMIT"
    if request.price is None or request.stop_price is None:
        raise ValidationError("Price and stop price are required for STOP_LIMIT orders.")
    response = client.place_order(_build_api_params(request))
    return OrderResult.from_api_response(response)


def place_order(client: BinanceFuturesClient, request: OrderRequest) -> OrderResult:
    """Dispatch order placement to the correct handler."""
    dispatch = {
        "MARKET": place_market_order,
        "LIMIT": place_limit_order,
        "STOP_LIMIT": place_stop_limit_order,
    }
    handler = dispatch.get(request.order_type)
    if handler is None:
        return OrderResult.failure(f"Unsupported order type: {request.order_type}")
    return handler(client, request)
