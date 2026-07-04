"""Rich console output helpers for the trading bot CLI."""

import sys

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from bot.orders import OrderRequest, OrderResult

# Windows terminals may default to cp1252; force UTF-8 when supported.
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (OSError, ValueError):
        pass

console = Console()


def print_banner() -> None:
    banner = Text()
    banner.append("Binance Futures Testnet Bot", style="bold cyan")
    banner.append("\n", style="")
    banner.append("USDT-M | MARKET | LIMIT | STOP_LIMIT", style="dim")
    console.print(Panel(banner, border_style="cyan", padding=(1, 2), title="Trading Bot"))


def print_order_request(request: OrderRequest) -> None:
    table = Table(title="Order Request Summary", show_header=True, header_style="bold magenta")
    table.add_column("Field", style="cyan", no_wrap=True)
    table.add_column("Value", style="white")

    for field, value in request.summary().items():
        table.add_row(field, value)

    console.print()
    console.print(table)


def print_order_response(result: OrderResult) -> None:
    if result.success:
        table = Table(title="Order Response", show_header=True, header_style="bold green")
        table.add_column("Field", style="cyan", no_wrap=True)
        table.add_column("Value", style="white")

        for field, value in result.details().items():
            table.add_row(field, value)

        console.print()
        console.print(table)
        console.print()
        console.print("[bold green]SUCCESS: Order placed successfully.[/bold green]")
    else:
        console.print()
        console.print(f"[bold red]FAILED:[/bold red] {result.error_message}")


def print_error(message: str) -> None:
    console.print(f"\n[bold red]Error:[/bold red] {message}")


def print_info(message: str) -> None:
    console.print(f"[bold blue]Info:[/bold blue] {message}")


def print_success(message: str) -> None:
    console.print(f"[bold green]OK:[/bold green] {message}")
