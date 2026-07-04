"""Input validation for CLI order parameters."""

from decimal import Decimal, InvalidOperation

from bot.exceptions import ValidationError

VALID_SIDES = frozenset({"BUY", "SELL"})
VALID_ORDER_TYPES = frozenset({"MARKET", "LIMIT", "STOP_LIMIT"})


def _parse_positive_decimal(value: str, field_name: str) -> Decimal:
    try:
        parsed = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a valid number, got: {value!r}") from exc

    if parsed <= 0:
        raise ValidationError(f"{field_name} must be greater than zero, got: {value}")
    return parsed


def validate_symbol(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValidationError("Symbol cannot be empty.")
    if not symbol.isalnum() or len(symbol) < 5:
        raise ValidationError(
            f"Invalid symbol {symbol!r}. Expected format like BTCUSDT, ETHUSDT."
        )
    return symbol


def validate_side(side: str) -> str:
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Side must be BUY or SELL, got: {side!r}")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = order_type.strip().upper().replace("-", "_")
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got: {order_type!r}"
        )
    return order_type


def validate_quantity(quantity: str) -> Decimal:
    return _parse_positive_decimal(quantity, "Quantity")


def validate_price(price: str | None, required: bool = False, field_name: str = "Price") -> Decimal | None:
    if price is None or str(price).strip() == "":
        if required:
            raise ValidationError(f"{field_name} is required for this order type.")
        return None
    return _parse_positive_decimal(price, field_name)


def validate_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None = None,
    stop_price: str | None = None,
) -> dict:
    """Validate and normalize all order parameters. Returns a clean dict."""
    validated = {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validate_order_type(order_type),
        "quantity": validate_quantity(quantity),
    }

    if validated["order_type"] == "LIMIT":
        validated["price"] = validate_price(price, required=True)

    elif validated["order_type"] == "STOP_LIMIT":
        validated["price"] = validate_price(price, required=True, field_name="Limit price")
        validated["stop_price"] = validate_price(stop_price, required=True, field_name="Stop price")

    return validated
