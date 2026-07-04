"""CLI entry point for the Binance Futures Testnet trading bot."""

import sys
from typing import Optional

import typer

from bot.client import BinanceFuturesClient
from bot.display import (
    print_banner,
    print_error,
    print_info,
    print_order_request,
    print_order_response,
    print_success,
)
from bot.exceptions import ConfigurationError, TradingBotError, ValidationError
from bot.logging_config import setup_logging
from bot.orders import OrderRequest, place_order
from bot.validators import validate_order_params

app = typer.Typer(
    help="Place orders on Binance Futures Testnet (USDT-M).",
    add_completion=False,
    invoke_without_command=True,
    no_args_is_help=False,
)


def run_order(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
    ping: bool = False,
    interactive_confirm: bool = True,
) -> int:
    logger = setup_logging()
    print_banner()

    if ping:
        try:
            client = BinanceFuturesClient()
            client.ping()
            print_success("Connected to Binance Futures Testnet.")
            logger.info("Ping successful")
            return 0
        except ConfigurationError as exc:
            print_error(str(exc))
            print_info("Copy .env.example to .env and add your testnet API keys.")
            return 1
        except TradingBotError as exc:
            print_error(str(exc))
            return 1

    try:
        validated = validate_order_params(symbol, side, order_type, quantity, price, stop_price)
    except ValidationError as exc:
        print_error(str(exc))
        logger.warning("Validation failed: %s", exc)
        return 1

    try:
        client = BinanceFuturesClient()
    except ConfigurationError as exc:
        print_error(str(exc))
        print_info("Copy .env.example to .env and add your testnet API keys.")
        return 1

    request = OrderRequest(
        symbol=validated["symbol"],
        side=validated["side"],
        order_type=validated["order_type"],
        quantity=validated["quantity"],
        price=validated.get("price"),
        stop_price=validated.get("stop_price"),
    )

    print_order_request(request)

    if interactive_confirm:
        from rich.prompt import Confirm

        if not Confirm.ask("\n[bold yellow]Place this order?[/bold yellow]", default=True):
            print_info("Order cancelled by user.")
            logger.info("Order cancelled by user before submission")
            return 0

    logger.info("Submitting order: %s", request.summary())

    try:
        result = place_order(client, request)
    except TradingBotError as exc:
        print_error(str(exc))
        logger.error("Order placement failed: %s", exc)
        return 1

    print_order_response(result)

    if result.success:
        logger.info(
            "Order success | orderId=%s status=%s executedQty=%s avgPrice=%s",
            result.order_id,
            result.status,
            result.executed_qty,
            result.avg_price,
        )
        return 0

    logger.error("Order failed: %s", result.error_message)
    return 1


def interactive_flow() -> int:
    """Guided prompts when launched with no arguments."""
    from rich.prompt import Prompt

    print_banner()
    print_info("Interactive mode — press Enter to accept defaults.\n")

    symbol = Prompt.ask("[cyan]Symbol[/cyan]", default="BTCUSDT")
    side = Prompt.ask("[cyan]Side[/cyan] (BUY/SELL)", default="BUY")
    order_type = Prompt.ask(
        "[cyan]Order type[/cyan] (MARKET/LIMIT/STOP_LIMIT)",
        default="MARKET",
    )
    quantity = Prompt.ask("[cyan]Quantity[/cyan]", default="0.001")

    price: Optional[str] = None
    stop_price: Optional[str] = None
    normalized_type = order_type.strip().upper().replace("-", "_")

    if normalized_type in {"LIMIT", "STOP_LIMIT"}:
        price = Prompt.ask("[cyan]Limit price[/cyan]")
    if normalized_type == "STOP_LIMIT":
        stop_price = Prompt.ask("[cyan]Stop (trigger) price[/cyan]")

    return run_order(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
        interactive_confirm=True,
    )


@app.callback()
def main(
    ctx: typer.Context,
    symbol: Optional[str] = typer.Option(None, "--symbol", "-s", help="Trading pair, e.g. BTCUSDT"),
    side: Optional[str] = typer.Option(None, "--side", help="BUY or SELL"),
    order_type: Optional[str] = typer.Option(None, "--type", "-t", help="MARKET, LIMIT, or STOP_LIMIT"),
    quantity: Optional[str] = typer.Option(None, "--quantity", "-q", help="Order quantity"),
    price: Optional[str] = typer.Option(None, "--price", "-p", help="Limit price (required for LIMIT)"),
    stop_price: Optional[str] = typer.Option(
        None, "--stop-price", help="Trigger price (required for STOP_LIMIT)"
    ),
    ping: bool = typer.Option(False, "--ping", help="Test connectivity only"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
) -> None:
    """
    Binance Futures Testnet Trading Bot (USDT-M).

    Examples:

      python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 -y

      python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000 -y

      python cli.py --ping

      python cli.py
    """
    has_order_args = any([symbol, side, order_type, quantity, price, stop_price])

    if ping:
        raise typer.Exit(run_order("", "", "", "", ping=True))

    if not has_order_args:
        raise typer.Exit(interactive_flow())

    missing = [name for name, val in [("symbol", symbol), ("side", side), ("type", order_type), ("quantity", quantity)] if not val]
    if missing:
        print_error(f"Missing required arguments: {', '.join(missing)}")
        print_info("Run `python cli.py` for interactive mode or `python cli.py --help` for usage.")
        raise typer.Exit(1)

    raise typer.Exit(
        run_order(
            symbol=symbol or "",
            side=side or "",
            order_type=order_type or "",
            quantity=quantity or "",
            price=price,
            stop_price=stop_price,
            interactive_confirm=not yes,
        )
    )


if __name__ == "__main__":
    app()
