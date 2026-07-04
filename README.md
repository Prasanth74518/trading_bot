# Binance Futures Testnet Trading Bot

A small Python CLI application that places **MARKET**, **LIMIT**, and **STOP_LIMIT** orders on **Binance Futures Testnet (USDT-M)**. Built with a clean layered architecture, structured logging, and rich terminal UX.

## Features

- **Order types:** MARKET, LIMIT, STOP_LIMIT (bonus)
- **Sides:** BUY and SELL
- **CLI modes:** direct flags or interactive guided prompts
- **Layers:** client (API) · orders · validators · display · CLI
- **Logging:** all API requests, responses, and errors → `logs/trading_bot.log`
- **Error handling:** validation, API errors, network failures, missing credentials

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (HMAC signing)
│   ├── orders.py          # Order placement logic & result models
│   ├── validators.py      # Input validation
│   ├── exceptions.py      # Domain exceptions
│   ├── logging_config.py  # File + console logging setup
│   └── display.py         # Rich terminal output (tables, colors)
├── cli.py                 # CLI entry point (Typer + Rich)
├── logs/
│   └── samples/           # Sample log files for submission
├── .env.example
├── requirements.txt
└── README.md
```

## Prerequisites

1. **Python 3.10+**
2. **Binance Futures Testnet account**
   - Register at [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
   - Generate API Key + Secret under **API Management**
   - Fund your testnet wallet with fake USDT (via the testnet dashboard)

## Setup

```bash
# 1. Clone or unzip the project
cd trading_bot

# 2. Create a virtual environment (recommended)
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure API credentials
copy .env.example .env        # Windows
# cp .env.example .env        # macOS / Linux

# Edit .env and paste your testnet keys:
# BINANCE_API_KEY=...
# BINANCE_API_SECRET=...
```

## How to Run

### Test connectivity

```bash
python cli.py --ping
```

### Place a MARKET order (BUY)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --yes
```

### Place a LIMIT order (SELL)

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000 --yes
```

### Place a STOP_LIMIT order (bonus)

```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.001 --price 95000 --stop-price 96000 --yes
```

### Interactive mode (enhanced UX)

Run without arguments for a guided menu with defaults and confirmation:

```bash
python cli.py
```

## CLI Arguments

| Argument | Short | Required | Description |
|----------|-------|----------|-------------|
| `--symbol` | `-s` | Yes* | Trading pair, e.g. `BTCUSDT` |
| `--side` | | Yes* | `BUY` or `SELL` |
| `--type` | `-t` | Yes* | `MARKET`, `LIMIT`, or `STOP_LIMIT` |
| `--quantity` | `-q` | Yes* | Order quantity, e.g. `0.001` |
| `--price` | `-p` | LIMIT / STOP_LIMIT | Limit price |
| `--stop-price` | | STOP_LIMIT | Trigger price |
| `--ping` | | No | Test API connectivity only |
| `--yes` | `-y` | No | Skip confirmation prompt |

\*Not required in interactive mode (no arguments).

## Sample Output

```
╭──────────────────────────────────────────────────────────╮
│  ⚡ Binance Futures Testnet Bot                          │
│  USDT-M • MARKET • LIMIT • STOP_LIMIT                    │
╰──────────────────────────────────────────────────────────╯

        Order Request Summary
┏━━━━━━━━━━┳━━━━━━━━━━┓
┃ Field    ┃ Value    ┃
┡━━━━━━━━━━╇━━━━━━━━━━┩
│ Symbol   │ BTCUSDT  │
│ Side     │ BUY      │
│ Type     │ MARKET   │
│ Quantity │ 0.001    │
└──────────┴──────────┘

        Order Response
┏━━━━━━━━━━━━━━┳━━━━━━━━━━━┓
┃ Field        ┃ Value     ┃
┡━━━━━━━━━━━━━━╇━━━━━━━━━━━┩
│ Order ID     │ 12345678  │
│ Status       │ FILLED    │
│ Executed Qty │ 0.001     │
│ Avg Price    │ 67234.50  │
└──────────────┴───────────┘

✓ Order placed successfully!
```

## Logging

All activity is logged to **`logs/trading_bot.log`** including:

- API request method, endpoint, and parameters (signature redacted)
- API responses
- Validation failures
- Network and API errors

Sample log files for submission are in **`logs/samples/`**:

- `market_order.log` — example MARKET order flow
- `limit_order.log` — example LIMIT order flow

## Assumptions

| Topic | Assumption |
|-------|------------|
| **Base URL** | `https://testnet.binancefuture.com` (per task spec) |
| **Market** | USDT-M perpetual futures only |
| **HTTP client** | Direct REST via `requests` (no `python-binance` SDK) |
| **Auth** | HMAC-SHA256 signed requests with `recvWindow=10000` |
| **LIMIT orders** | `timeInForce=GTC` |
| **STOP_LIMIT** | Mapped to Binance `STOP` type with `stopPrice` + `price` |
| **Credentials** | Loaded from `.env` via `python-dotenv` |
| **Minimum qty** | Follows Binance testnet symbol rules (e.g. BTC ≥ 0.001) |

## Error Handling

| Error | Handling |
|-------|----------|
| Invalid symbol / side / type / quantity | `ValidationError` with clear message |
| Missing price for LIMIT | Validation blocks before API call |
| Missing API keys | `ConfigurationError` with setup hint |
| Binance API rejection | `APIError` with code + message from exchange |
| Timeout / connection failure | `NetworkError` with retry guidance |

## Tech Stack

- **Python 3.10+**
- **requests** — REST API calls
- **Typer** — CLI argument parsing
- **Rich** — terminal tables, colors, interactive prompts
- **python-dotenv** — environment variable loading

## License

MIT — for evaluation purposes.
