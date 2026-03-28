# Binance Futures Testnet — Trading Bot

A clean, structured Python CLI application that places **MARKET**, **LIMIT**, and **TWAP** (Time-Weighted Average Price) orders on the [Binance Futures Testnet (USDT-M)](https://testnet.binancefuture.com) with full logging and error handling.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API wrapper (HMAC signing, retries)
│   ├── orders.py          # MARKET / LIMIT / TWAP placement
│   ├── validators.py      # Input validation helpers
│   ├── logging_config.py  # Dual logging (file + console)
│   └── cli.py             # Click CLI entry point
├── logs/                  # Auto-created; contains trading_bot.log
├── tests/
│   └── test_validators.py
├── .env.example
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Binance Futures Testnet Credentials

1. Go to **https://testnet.binancefuture.com**
2. Log in (create an account if needed)
3. Navigate to **API Management** → generate an API Key + Secret

### 2. Clone / Download and Install

```bash
cd trading_bot
pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
cp .env.example .env
# Edit .env and fill in your API key and secret
```

`.env`:
```
BINANCE_BASE_URL=https://testnet.binancefuture.com
BINANCE_API_KEY=<your_key>
BINANCE_API_SECRET=<your_secret>
```

---

## Usage

### Place a MARKET order

```bash
python -m bot.cli place-order \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

### Place a LIMIT order

```bash
python -m bot.cli place-order \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 90000
```

### Place a TWAP order *(Bonus)*

Executes an algorithmic Time-Weighted Average Price order that splits the total quantity into smaller slices executed over a specified duration.

```bash
python -m bot.cli place-order \
  --symbol BTCUSDT \
  --side BUY \
  --type TWAP \
  --quantity 0.006 \
  --duration 10 \
  --partitions 3
```

### All options

| Option | Required | Description |
|---|---|---|
| `--symbol` / `-s` | ✅ | Trading pair (e.g. `BTCUSDT`) |
| `--side` | ✅ | `BUY` or `SELL` |
| `--type` | ✅ | `MARKET`, `LIMIT`, or `TWAP` |
| `--quantity` / `-q` | ✅ | Positive float |
| `--price` / `-p` | LIMIT | Limit price |
| `--duration` | TWAP | Duration in seconds |
| `--partitions` | TWAP | Number of slices to divide the order into (min 2) |
| `--tif` | Optional | `GTC` (default), `IOC`, `FOK` (for LIMIT orders) |

### Get help

```bash
python -m bot.cli --help
python -m bot.cli place-order --help
```

---

## Logging

Every run appends structured records to `logs/trading_bot.log`:

```
2026-03-28T10:00:01 | DEBUG    | trading_bot | REQUEST  method=POST url=https://...
2026-03-28T10:00:02 | DEBUG    | trading_bot | RESPONSE status=200 body={"orderId":...}
2026-03-28T10:00:02 | INFO     | trading_bot | MARKET order placed successfully. orderId=12345 ...
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Assumptions

- **TWAP Bonus**: Handled client-side by splitting the order into `partitions` and sleeping between MARKET executions.
- Minimum quantity and notional filters apply (e.g. BTCUSDT requires minimum 0.001 BTC per slice, and minimum $100 notional per order). Ensure you use a large enough `quantity` relative to `partitions`. Check `GET /fapi/v1/exchangeInfo` for exact filters.
- Credentials are loaded from a `.env` file (never hardcoded).
- Network errors are retried up to 3 times with exponential backoff.
