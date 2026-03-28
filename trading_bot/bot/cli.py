"""
cli.py
------
Click-based CLI entry point for the Binance Futures trading bot.

Usage examples
--------------
  python -m bot.cli place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.002
  python -m bot.cli place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.002 --price 90000
  python -m bot.cli place-order --symbol BTCUSDT --side BUY --type TWAP --quantity 0.005 --duration 10 --partitions 3
"""

from __future__ import annotations

import sys

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

from .client import BinanceFuturesClient, BinanceAPIError
from .logging_config import logger
from .orders import place_market_order, place_limit_order, place_twap_order
console = Console()

# Re-alias so validators.py stays independent of click
try:
    from .validators import validate_order_params  # noqa – not used here directly
except ImportError:
    pass


# ── Helpers ───────────────────────────────────────────────────────────────────

def _print_request_summary(params: dict) -> None:
    table = Table(title="Order Request", box=box.ROUNDED, style="cyan")
    table.add_column("Field", style="bold")
    table.add_column("Value")
    for k, v in params.items():
        if v is not None:
            table.add_row(str(k), str(v))
    console.print(table)


def _print_response_details(resp: dict) -> None:
    table = Table(title="Order Response", box=box.ROUNDED, style="green")
    table.add_column("Field", style="bold")
    table.add_column("Value")
    for k, v in resp.items():
        if v is not None and v != "":
            table.add_row(str(k), str(v))
    console.print(table)


def _print_success(message: str) -> None:
    console.print(Panel(f"[bold green]✔ {message}[/bold green]", expand=False))


def _print_error(message: str) -> None:
    console.print(Panel(f"[bold red]✘ {message}[/bold red]", expand=False))


def _get_client() -> BinanceFuturesClient | None:
    try:
        return BinanceFuturesClient()
    except EnvironmentError as exc:
        _print_error(str(exc))
        logger.error("Client initialisation failed: %s", exc)
        return None


# ── CLI ───────────────────────────────────────────────────────────────────────

@click.group()
def cli():
    """Binance Futures Testnet — Simple Trading Bot CLI"""


@cli.command("place-order")
@click.option("--symbol", "-s", required=True, help="Trading pair, e.g. BTCUSDT")
@click.option(
    "--side",
    required=True,
    type=click.Choice(["BUY", "SELL"], case_sensitive=False),
    help="Order side: BUY or SELL",
)
@click.option(
    "--type",
    "order_type",
    required=True,
    type=click.Choice(["MARKET", "LIMIT", "TWAP"], case_sensitive=False),
    help="Order type: MARKET, LIMIT, or TWAP",
)
@click.option(
    "--quantity",
    "-q",
    required=True,
    type=float,
    help="Order quantity (positive number)",
)
@click.option(
    "--price",
    "-p",
    default=None,
    type=float,
    help="Limit price (required for LIMIT orders)",
)
@click.option(
    "--duration",
    default=None,
    type=int,
    help="Duration in seconds (required for TWAP orders)",
)
@click.option(
    "--partitions",
    default=None,
    type=int,
    help="Number of slices (required for TWAP orders, min 2)",
)
@click.option(
    "--tif",
    default="GTC",
    type=click.Choice(["GTC", "IOC", "FOK"], case_sensitive=False),
    show_default=True,
    help="Time-in-force for LIMIT orders",
)
def place_order(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None,
    duration: int | None,
    partitions: int | None,
    tif: str,
):
    """Place a MARKET, LIMIT, or TWAP order on the Binance Futures Testnet."""

    order_type = order_type.upper()
    side = side.upper()

    console.rule("[bold blue]Binance Futures Testnet — Order Placement[/bold blue]")

    client = _get_client()
    if client is None:
        sys.exit(1)

    try:
        if order_type == "MARKET":
            result = place_market_order(client, symbol, side, quantity)

        elif order_type == "LIMIT":
            if price is None:
                _print_error("--price is required for LIMIT orders.")
                sys.exit(1)
            result = place_limit_order(client, symbol, side, quantity, price, tif)

        elif order_type == "TWAP":
            missing = []
            if duration is None:
                missing.append("--duration")
            if partitions is None:
                missing.append("--partitions")
            if missing:
                _print_error(f"{' and '.join(missing)} {'are' if len(missing) > 1 else 'is'} required for TWAP orders.")
                sys.exit(1)
            result = place_twap_order(client, symbol, side, quantity, duration, partitions)

        else:
            _print_error(f"Unsupported order type: {order_type}")
            sys.exit(1)

    except ValueError as exc:
        _print_error(f"Validation error: {exc}")
        logger.error("Validation error: %s", exc)
        sys.exit(1)

    except BinanceAPIError as exc:
        _print_error(f"Binance API error: {exc}")
        logger.error("Binance API error: %s", exc)
        sys.exit(1)

    except Exception as exc:
        _print_error(f"Unexpected error: {exc}")
        logger.exception("Unexpected error during order placement")
        sys.exit(1)

    # ── Print results ────────────────────────────────────────────────────────
    _print_request_summary(result["order_request"])
    _print_response_details(result["order_response"])
    _print_success(result["message"])


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    cli()
