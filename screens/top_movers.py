"""
Top Movers Module - Top Gainers and Losers with Full Market Scan
"""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.columns import Columns
from rich import print
from questionary import select


class TopMovers:
    """Show top gainers and losers with full market scan option"""

    def __init__(self):
        self.console = Console()

    def run(self):
        print("\n" + "=" * 60)
        print("[bold cyan]TOP MOVERS - Indonesian Stocks[/bold cyan]")
        print("=" * 60)

        scan_all = self._ask_scan_mode()

        if scan_all:
            print(
                "\n[bold yellow]Scanning ALL Indonesian stocks (900+ stocks)...[/bold yellow]"
            )
            print("[dim]This may take 30-60 seconds...[/dim]")
        else:
            print("\n[bold cyan]Fetching top stocks data...[/bold cyan]")

        data = self._fetch_data(scan_all)

        if not data:
            print("[bold red]Could not fetch market data[/bold red]")
            return

        if data.get("total_scanned"):
            print(f"\n[dim]Scanned {data['total_scanned']} stocks total[/dim]")

        self._show_gainers(data.get("gainers", []))
        self._show_losers(data.get("losers", []))

        if data.get("gainers") or data.get("losers"):
            self._ask_ai_analysis(data)

    def _ask_scan_mode(self) -> bool:
        try:
            answer = select(
                message="Scan mode:",
                choices=[
                    "Quick Scan (top 30 stocks, ~5 sec)",
                    "Full Market Scan (ALL 900+ stocks, ~30-60 sec)",
                ],
            ).ask()

            return "Full" in answer if answer else False
        except:
            return False

    def _fetch_data(self, scan_all: bool = False) -> dict:
        from data.data_provider import DataProvider

        provider = DataProvider()
        return provider.get_top_movers(limit=15, scan_all=scan_all)

    def _show_gainers(self, gainers: list):
        print("\n")
        print(
            Panel(
                Text("TOP GAINERS", justify="center", style="bold green"),
                title="[bold green]TOP GAINERS[/bold green]",
                border_style="green",
            )
        )

        if not gainers:
            print("  [dim]No gainers found[/dim]")
            return

        table = Table(border_style="green", show_header=True, header_style="bold green")
        table.add_column("No.", justify="center", style="dim", width=4)
        table.add_column("Ticker", justify="center", style="bold yellow")
        table.add_column("Name", justify="left", style="white", max_width=25)
        table.add_column("Price", justify="right", style="green")
        table.add_column("Change", justify="right", style="bold green")
        table.add_column("Volume", justify="right", style="dim")

        for i, stock in enumerate(gainers, 1):
            change_str = f"+{stock['change_pct']:.2f}%"
            volume_str = self._format_volume(stock.get("volume", 0))

            table.add_row(
                str(i),
                f"[bold]{stock['ticker']}[/bold]",
                stock.get("name", "N/A")[:25],
                f"{stock['price']:,.0f}",
                f"[bold green]{change_str}[/bold green]",
                volume_str,
            )

        print(table)

    def _show_losers(self, losers: list):
        print("\n")
        print(
            Panel(
                Text("TOP LOSERS", justify="center", style="bold red"),
                title="[bold red]TOP LOSERS[/bold red]",
                border_style="red",
            )
        )

        if not losers:
            print("  [dim]No losers found[/dim]")
            return

        table = Table(border_style="red", show_header=True, header_style="bold red")
        table.add_column("No.", justify="center", style="dim", width=4)
        table.add_column("Ticker", justify="center", style="bold yellow")
        table.add_column("Name", justify="left", style="white", max_width=25)
        table.add_column("Price", justify="right", style="green")
        table.add_column("Change", justify="right", style="bold red")
        table.add_column("Volume", justify="right", style="dim")

        for i, stock in enumerate(losers, 1):
            change_str = f"{stock['change_pct']:.2f}%"
            volume_str = self._format_volume(stock.get("volume", 0))

            table.add_row(
                str(i),
                f"[bold]{stock['ticker']}[/bold]",
                stock.get("name", "N/A")[:25],
                f"{stock['price']:,.0f}",
                f"[bold red]{change_str}[/bold red]",
                volume_str,
            )

        print(table)

    def _format_volume(self, volume: int) -> str:
        if volume >= 1_000_000_000:
            return f"{volume / 1_000_000_000:.2f}B"
        elif volume >= 1_000_000:
            return f"{volume / 1_000_000:.2f}M"
        elif volume >= 1_000:
            return f"{volume / 1_000:.2f}K"
        else:
            return str(volume)

    def _ask_ai_analysis(self, data: dict):
        try:
            answer = select(
                message="Want AI analysis?",
                choices=[
                    "Analyze top gainers",
                    "Analyze top losers",
                    "Analyze both",
                    "No thanks",
                ],
            ).ask()

            if "No" in answer or not answer:
                return

            from screens.ai_analysis import AIAnalysis

            ai = AIAnalysis()

            if "gainers" in answer or "both" in answer:
                print("\n[bold green]Analyzing top gainers...[/bold green]")
                for stock in data.get("gainers", [])[:3]:
                    self._analyze_single_stock(ai, stock)

            if "losers" in answer or "both" in answer:
                print("\n[bold red]Analyzing top losers...[/bold red]")
                for stock in data.get("losers", [])[:3]:
                    self._analyze_single_stock(ai, stock)

        except Exception as e:
            print(f"[dim]AI analysis skipped: {e}[/dim]")

    def _analyze_single_stock(self, ai, stock: dict):
        from data.data_provider import DataProvider
        from indicators.technical import TechnicalIndicators

        ticker = stock.get("full_ticker", f"{stock['ticker']}.JK")

        dp = DataProvider()
        indicators = TechnicalIndicators()

        df = dp.get_historical_data(ticker, period="3mo")
        if df is not None and not df.empty:
            analysis = indicators.calculate_all(df, ticker)
            if analysis:
                ai.analyze_stocks([analysis])
