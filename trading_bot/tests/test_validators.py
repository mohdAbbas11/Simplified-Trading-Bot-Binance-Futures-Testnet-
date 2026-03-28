"""
tests/test_validators.py
-----------------------
Unit tests for bot/validators.py — no API calls, fully offline.
"""

import pytest
import sys
import os

# Ensure the project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
    validate_order_params,
)


# ── validate_symbol ───────────────────────────────────────────────────────────

class TestValidateSymbol:
    def test_valid_symbol(self):
        assert validate_symbol("btcusdt") == "BTCUSDT"

    def test_symbol_with_spaces(self):
        assert validate_symbol("  ethusdt  ") == "ETHUSDT"

    def test_empty_symbol_raises(self):
        with pytest.raises(ValueError, match="must not be empty"):
            validate_symbol("")

    def test_symbol_with_special_chars_raises(self):
        with pytest.raises(ValueError, match="only letters and digits"):
            validate_symbol("BTC-USDT")

    def test_symbol_too_short_raises(self):
        with pytest.raises(ValueError, match="length must be between"):
            validate_symbol("BT")


# ── validate_side ─────────────────────────────────────────────────────────────

class TestValidateSide:
    def test_valid_buy(self):
        assert validate_side("buy") == "BUY"

    def test_valid_sell(self):
        assert validate_side("SELL") == "SELL"

    def test_invalid_side_raises(self):
        with pytest.raises(ValueError, match="not valid"):
            validate_side("LONG")

    def test_empty_side_raises(self):
        with pytest.raises(ValueError, match="must not be empty"):
            validate_side("")


# ── validate_order_type ───────────────────────────────────────────────────────

class TestValidateOrderType:
    def test_market(self):
        assert validate_order_type("market") == "MARKET"

    def test_limit(self):
        assert validate_order_type("LIMIT") == "LIMIT"

    def test_stop_limit(self):
        assert validate_order_type("stop_limit") == "STOP_LIMIT"

    def test_invalid_type_raises(self):
        with pytest.raises(ValueError, match="not valid"):
            validate_order_type("OCO")


# ── validate_quantity ─────────────────────────────────────────────────────────

class TestValidateQuantity:
    def test_positive_float(self):
        assert validate_quantity(0.001) == 0.001

    def test_string_quantity(self):
        assert validate_quantity("1.5") == 1.5

    def test_zero_raises(self):
        with pytest.raises(ValueError, match="greater than zero"):
            validate_quantity(0)

    def test_negative_raises(self):
        with pytest.raises(ValueError, match="greater than zero"):
            validate_quantity(-5)

    def test_non_numeric_raises(self):
        with pytest.raises(ValueError, match="numeric value"):
            validate_quantity("abc")


# ── validate_price ────────────────────────────────────────────────────────────

class TestValidatePrice:
    def test_valid_price(self):
        assert validate_price(90000.0) == 90000.0

    def test_none_not_required(self):
        assert validate_price(None, required=False) is None

    def test_none_required_raises(self):
        with pytest.raises(ValueError, match="required"):
            validate_price(None, required=True)

    def test_zero_required_raises(self):
        with pytest.raises(ValueError, match="required"):
            validate_price(0, required=True)

    def test_negative_raises(self):
        with pytest.raises(ValueError, match="greater than zero"):
            validate_price(-100)


# ── validate_stop_price ───────────────────────────────────────────────────────

class TestValidateStopPrice:
    def test_valid_stop_price(self):
        assert validate_stop_price(89500.0) == 89500.0

    def test_none_not_required(self):
        assert validate_stop_price(None, required=False) is None

    def test_none_required_raises(self):
        with pytest.raises(ValueError, match="required"):
            validate_stop_price(None, required=True)


# ── validate_order_params ─────────────────────────────────────────────────────

class TestValidateOrderParams:
    def test_market_order(self):
        result = validate_order_params("btcusdt", "buy", "market", 0.001)
        assert result["symbol"] == "BTCUSDT"
        assert result["side"] == "BUY"
        assert result["order_type"] == "MARKET"
        assert result["quantity"] == 0.001
        assert result["price"] is None
        assert result["stop_price"] is None

    def test_limit_order_requires_price(self):
        with pytest.raises(ValueError, match="required"):
            validate_order_params("BTCUSDT", "SELL", "LIMIT", 0.001, price=None)

    def test_limit_order_with_price(self):
        result = validate_order_params("ETHUSDT", "BUY", "LIMIT", 1.0, price=3000)
        assert result["price"] == 3000.0

    def test_stop_limit_requires_price_and_stop_price(self):
        with pytest.raises(ValueError):
            validate_order_params("BTCUSDT", "SELL", "STOP_LIMIT", 0.001, price=89000, stop_price=None)

    def test_stop_limit_full(self):
        result = validate_order_params(
            "BTCUSDT", "SELL", "STOP_LIMIT", 0.001, price=89000, stop_price=89500
        )
        assert result["stop_price"] == 89500.0
