"""
validators.py
-------------
Pure validation helpers.  Each function raises ValueError with a
descriptive message on bad input – no side-effects, fully testable.
"""

from __future__ import annotations

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "TWAP"}

# Binance symbol names are all uppercase letters + digits, e.g. BTCUSDT
SYMBOL_MIN_LEN = 3
SYMBOL_MAX_LEN = 20


def validate_symbol(symbol: str) -> str:
    """Return the normalised (upper-cased) symbol or raise ValueError."""
    if not symbol:
        raise ValueError("Symbol must not be empty.")
    symbol = symbol.strip().upper()
    if not symbol.isalnum():
        raise ValueError(
            f"Symbol '{symbol}' must contain only letters and digits (e.g. BTCUSDT)."
        )
    if not (SYMBOL_MIN_LEN <= len(symbol) <= SYMBOL_MAX_LEN):
        raise ValueError(
            f"Symbol '{symbol}' length must be between {SYMBOL_MIN_LEN} and {SYMBOL_MAX_LEN} characters."
        )
    return symbol


def validate_side(side: str) -> str:
    """Return the normalised side or raise ValueError."""
    if not side:
        raise ValueError("Side must not be empty.")
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Side '{side}' is not valid. Choose from: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """Return the normalised order type or raise ValueError."""
    if not order_type:
        raise ValueError("Order type must not be empty.")
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type '{order_type}' is not valid. "
            f"Choose from: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: float | str) -> float:
    """Return the validated quantity (positive float) or raise ValueError."""
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity '{quantity}' must be a numeric value.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than zero. Got: {qty}.")
    return qty


def validate_price(price: float | str | None, *, required: bool = False) -> float | None:
    """
    Return validated price or None.
    If required=True (LIMIT orders) and price is None/0, raise.
    """
    if price is None or price == 0:
        if required:
            raise ValueError("Price is required and must be greater than zero for this order type.")
        return None
    try:
        p = float(price)
    except (TypeError, ValueError):
        raise ValueError(f"Price '{price}' must be a numeric value.")
    if p <= 0:
        raise ValueError(f"Price must be greater than zero. Got: {p}.")
    return p


def validate_twap_duration(duration: int | str | None, *, required: bool = False) -> int | None:
    """Validate TWAP duration in seconds."""
    if duration is None or duration == 0:
        if required:
            raise ValueError("Duration is required for TWAP orders.")
        return None
    try:
        d = int(duration)
    except (TypeError, ValueError):
        raise ValueError(f"Duration '{duration}' must be an integer.")
    if d <= 0:
        raise ValueError(f"Duration must be greater than zero. Got: {d}.")
    return d

def validate_twap_partitions(partitions: int | str | None, *, required: bool = False) -> int | None:
    """Validate TWAP partitions (number of slices)."""
    if partitions is None or partitions == 0:
        if required:
            raise ValueError("Partitions is required for TWAP orders.")
        return None
    try:
        p = int(partitions)
    except (TypeError, ValueError):
        raise ValueError(f"Partitions '{partitions}' must be an integer.")
    if p < 2:
        raise ValueError(f"Partitions must be at least 2 for TWAP. Got: {p}.")
    return p


def validate_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float | str,
    price: float | str | None = None,
    duration: int | str | None = None,
    partitions: int | str | None = None,
) -> dict:
    """
    Validate all order parameters and return a normalised dict.
    Raises ValueError describing the first problem found.
    """
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    order_type = validate_order_type(order_type)
    quantity = validate_quantity(quantity)

    is_limit_type = order_type == "LIMIT"
    is_twap_type = order_type == "TWAP"

    price = validate_price(price, required=is_limit_type)
    duration = validate_twap_duration(duration, required=is_twap_type)
    partitions = validate_twap_partitions(partitions, required=is_twap_type)

    return {
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "quantity": quantity,
        "price": price,
        "duration": duration,
        "partitions": partitions,
    }
