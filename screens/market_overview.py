"""
Market Overview Module - Market Sentiment & Top Movers
"""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.columns import Columns
from rich import print
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TaskProgressColumn,
)


class MarketOverview:
    """Show market overview"""

    def __init__(self):
        self.console = Console()

    def run(self):
        """Show market overview"""
        print("\n" + "=" * 60)
        print("[bold cyan]📊 MARKET OVERVIEW - Indonesian Stocks[/bold cyan]")
        print("=" * 60)

        # Fetch market data
        print("\n[bold cyan]📈 Fetching market data...[/bold cyan]")

        data = self._fetch_market_data()

        if not data:
            print("[bold red]❌ Could not fetch market data[/bold red]")
            return

        # Display sections
        self._show_market_summary(data)
        self._show_top_movers(data)
        self._show_sector_performance(data)

    def _fetch_market_data(self) -> dict:
        """Fetch market data"""
        from data.data_provider import DataProvider

        provider = DataProvider()

        # Market summary
        summary = provider.get_market_summary()

        # Top movers candidates
        top_stocks = [
            "BBCA.JK",
            "BBRI.JK",
            "TLKM.JK",
            "UNVR.JK",
            "ASII.JK",
            "HMSP.JK",
            "ANTM.JK",
            "PTBA.JK",
        ]

        movers = provider.get_multiple_stocks(top_stocks, show_progress=True)

        # Sector data
        sectors = provider.get_sector_performance()

        return {
            "summary": summary,
            "movers": movers,
            "sectors": sectors,
        }

    def _show_market_summary(self, data: dict):
        """Show market summary"""
        summary = data.get("summary", {})

        if not summary:
            return

        print("\n")
        print(
            Panel(
                Text("MARKET SUMMARY", justify="center", style="bold cyan"),
                title="[bold cyan]📈 INDEX SUMMARY[/bold cyan]",
                border_style="cyan",
            )
        )

        for ticker, info in summary.items():
            ticker_name = ticker.replace(".JK", "").replace("^", "")

            price = info.get("price", 0)
            prev_close = info.get("previous_close", 0)

            if prev_close > 0:
                change = ((price - prev_close) / prev_close) * 100
                change_str = f"{change:+.2f}%"
                change_color = "green" if change > 0 else "red"
            else:
                change_str = "N/A"
                change_color = "white"

            print(
                f"  [bold]{ticker_name}[/bold]: [green]{price:,.0f}[/green] [{change_color}]{change_str}[/{change_color}]"
            )

    def _show_top_movers(self, data: dict):
        """Show top movers"""
        movers = data.get("movers", {})

        if not movers:
            return

        # Calculate gains and losses
        gainers = []
        losers = []

        for ticker, info in movers.items():
            price = info.get("price", 0)
            prev_close = info.get("previous_close", 0)

            if prev_close > 0:
                pct_change = ((price - prev_close) / prev_close) * 100

                stock_data = {
                    "ticker": ticker.replace(".JK", ""),
                    "price": price,
                    "change": pct_change,
                    "volume": info.get("volume", 0),
                }

                if pct_change > 0:
                    gainers.append(stock_data)
                else:
                    losers.append(stock_data)

        # Display gainers
        print("\n")
        print(
            Panel(
                Text("TOP GAINERS", justify="center", style="bold green"),
                title="[bold green]🚀 TOP GAINERS[/bold green]",
                border_style="green",
            )
        )

        if gainers:
            for i, stock in enumerate(gainers[:5], 1):
                change_str = f"+{stock['change']:.2f}%"
                print(
                    f"  {i}. [bold yellow]{stock['ticker']}[/bold yellow]: [green]{stock['price']:,.0f}[/green] [green]{change_str}[/green]"
                )
        else:
            print("  [dim]No gainers found[/dim]")

        # Display losers
        print("\n")
        print(
            Panel(
                Text("TOP LOSERS", justify="center", style="bold red"),
                title="[bold red]📉 TOP LOSERS[/bold red]",
                border_style="red",
            )
        )

        if losers:
            for i, stock in enumerate(losers[:5], 1):
                change_str = f"{stock['change']:.2f}%"
                print(
                    f"  {i}. [bold yellow]{stock['ticker']}[/bold yellow]: [green]{stock['price']:,.0f}[/green] [red]{change_str}[/red]"
                )
        else:
            print("  [dim]No losers found[/dim]")

    def _show_sector_performance(self, data: dict):
        """Show sector performance"""
        sectors = data.get("sectors", {})

        if not sectors:
            return

        print("\n")
        print(
            Panel(
                Text("SECTOR PERFORMANCE", justify="center", style="bold cyan"),
                title="[bold cyan]🏭 SECTOR PERFORMANCE[/bold cyan]",
                border_style="cyan",
            )
        )

        sector_table = Table(border_style="cyan")
        sector_table.add_column("Sector", style="dim")
        sector_table.add_column("Stocks", justify="right")

        for sector, data in sorted(
            sectors.items(), key=lambda x: x[1].get("avg_price", 0), reverse=True
        ):
            sector_table.add_row(sector, f"{data['stocks_count']}")

        print(sector_table)
