"""
orders.py
---------
High-level order placement functions.

Each function:
  1. Validates inputs via validators.py
  2. Builds the Binance API payload
  3. Calls BinanceFuturesClient.new_order()
  4. Logs request summary + response details
  5. Returns a structured result dict
"""

from __future__ import annotations

from typing import Any

from .client import BinanceFuturesClient
from .logging_config import logger
from .validators import validate_order_params


# ── Internal helper ───────────────────────────────────────────────────────────

def _extract_response_fields(resp: dict) -> dict:
    """Pick the key fields we always want to display."""
    return {
        "orderId": resp.get("orderId"),
        "symbol": resp.get("symbol"),
        "side": resp.get("side"),
        "type": resp.get("type"),
        "origQty": resp.get("origQty"),
        "executedQty": resp.get("executedQty"),
        "avgPrice": resp.get("avgPrice"),
        "price": resp.get("price"),
        "stopPrice": resp.get("stopPrice"),
        "status": resp.get("status"),
        "timeInForce": resp.get("timeInForce"),
    }


# ── Public order functions ────────────────────────────────────────────────────

def place_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: float | str,
) -> dict[str, Any]:
    """
    Place a MARKET order on Binance Futures Testnet.

    Returns a dict with keys: success, order_request, order_response, message.
    """
    params = validate_order_params(
        symbol=symbol,
        side=side,
        order_type="MARKET",
        quantity=quantity,
    )

    request_summary = {
        "symbol": params["symbol"],
        "side": params["side"],
        "type": "MARKET",
        "quantity": params["quantity"],
    }
    logger.info("Placing MARKET order: %s", request_summary)

    resp = client.new_order(
        symbol=params["symbol"],
        side=params["side"],
        type="MARKET",
        quantity=params["quantity"],
    )

    result = _extract_response_fields(resp)
    logger.info(
        "MARKET order placed successfully. orderId=%s status=%s executedQty=%s avgPrice=%s",
        result["orderId"],
        result["status"],
        result["executedQty"],
        result["avgPrice"],
    )

    return {
        "success": True,
        "order_request": request_summary,
        "order_response": result,
        "message": f"Market order placed successfully (orderId={result['orderId']}).",
    }


def place_limit_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: float | str,
    price: float | str,
    time_in_force: str = "GTC",
) -> dict[str, Any]:
    """
    Place a LIMIT order on Binance Futures Testnet.

    time_in_force: GTC (Good Till Cancelled, default), IOC, FOK.
    Returns a dict with keys: success, order_request, order_response, message.
    """
    params = validate_order_params(
        symbol=symbol,
        side=side,
        order_type="LIMIT",
        quantity=quantity,
        price=price,
    )

    request_summary = {
        "symbol": params["symbol"],
        "side": params["side"],
        "type": "LIMIT",
        "quantity": params["quantity"],
        "price": params["price"],
        "timeInForce": time_in_force,
    }
    logger.info("Placing LIMIT order: %s", request_summary)

    resp = client.new_order(
        symbol=params["symbol"],
        side=params["side"],
        type="LIMIT",
        quantity=params["quantity"],
        price=params["price"],
        timeInForce=time_in_force,
    )

    result = _extract_response_fields(resp)
    logger.info(
        "LIMIT order placed successfully. orderId=%s status=%s price=%s",
        result["orderId"],
        result["status"],
        result["price"],
    )

    return {
        "success": True,
        "order_request": request_summary,
        "order_response": result,
        "message": f"Limit order placed successfully (orderId={result['orderId']}).",
    }


def place_twap_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: float | str,
    duration: int | str,
    partitions: int | str,
) -> dict[str, Any]:
    """
    Execute a TWAP (Time-Weighted Average Price) algorithmic order.

    Divides the total *quantity* into *partitions* equal slices and executes
    them as MARKET orders spaced evenly over *duration* seconds.
    Returns a dict with keys: success, order_request, order_response, message.
    """
    import time
    from .validators import validate_order_params
    params = validate_order_params(
        symbol=symbol,
        side=side,
        order_type="TWAP",
        quantity=quantity,
        duration=duration,
        partitions=partitions,
    )

    total_qty = params["quantity"]
    duration_sec = params["duration"]
    num_parts = params["partitions"]

    slice_qty = round(total_qty / num_parts, 3) # Binance min step size typically 3 decimals for BTC
    if slice_qty <= 0:
        raise ValueError("Quantity too small to partition.")

    interval = duration_sec / (num_parts - 1) if num_parts > 1 else 0

    request_summary = {
        "symbol": params["symbol"],
        "side": params["side"],
        "type": "TWAP (Algo)",
        "totalQuantity": total_qty,
        "sliceQuantity": slice_qty,
        "duration": duration_sec,
        "partitions": num_parts,
        "intervalSec": interval,
    }
    logger.info("Starting TWAP execution: %s", request_summary)

    executed_ids = []
    
    for i in range(num_parts):
        is_last = (i == num_parts - 1)
        # Handle rounding errors on last slice
        current_qty = round(total_qty - (slice_qty * i), 3) if is_last else slice_qty
        
        logger.info("TWAP [%d/%d]: Placing %s MARKET order for %s %s", i + 1, num_parts, params["side"], current_qty, params["symbol"])
        
        try:
            resp = client.new_order(
                symbol=params["symbol"],
                side=params["side"],
                type="MARKET",
                quantity=current_qty,
            )
            executed_ids.append(resp.get("orderId"))
        except Exception as e:
            logger.error("TWAP slice [%d/%d] failed: %s", i + 1, num_parts, e)
            return {
                "success": False,
                "order_request": request_summary,
                "order_response": {"executed_ids": executed_ids, "error": str(e)},
                "message": f"TWAP aborted at slice {i+1} due to error: {e}",
            }

        if not is_last:
            logger.info("TWAP: Sleeping %.2fs until next slice...", interval)
            time.sleep(interval)

    logger.info("TWAP execution completed successfully. orderIds=%s", executed_ids)

    return {
        "success": True,
        "order_request": request_summary,
        "order_response": {
            "status": "COMPLETED",
            "executedSlices": len(executed_ids),
            "orderIds": executed_ids,
        },
        "message": f"TWAP order completed successfully ({len(executed_ids)} slices executed).",
    }
