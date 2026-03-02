"""
UI Components - Menu System
"""

from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from rich.align import Align
from questionary import select, text, confirm
import os


class Menu:
    """Interactive Menu System"""

    def _get_ihsg_display(self) -> str:
        """Get IHSG price display string"""
        try:
            from data.data_provider import DataProvider

            ihsg = DataProvider.get_ihsg_price()
            if ihsg and ihsg.get("price"):
                price = ihsg["price"]
                change_pct = ihsg.get("change_pct", 0)

                if change_pct >= 0:
                    return f"[bold green]IHSG: {price:,.2f} (+{change_pct:.2f}%)[/bold green]"
                else:
                    return (
                        f"[bold red]IHSG: {price:,.2f} ({change_pct:.2f}%)[/bold red]"
                    )
        except:
            pass
        return "[dim]IHSG: Loading...[/dim]"

    def show_main_menu(self):
        """Show main menu and return selection"""
        from rich.console import Console

        console = Console()

        menu_text = Text()
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[1] Quick Scan\n", style="white")
        menu_text.append("   Scan stocks with basic uptrend & volatility filters\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[2] Multi Screener\n", style="white")
        menu_text.append("   Multiple strategies: Value, Dividend, BSJP, BPJS, etc.\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[3] Stock Detail\n", style="white")
        menu_text.append("   View detailed stock info with chart & indicators\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[4] Quick Quote\n", style="white")
        menu_text.append("   Fast lookup for any stock price\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[5] Top Movers\n", style="white")
        menu_text.append("   View top gainers and losers today\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[6] AI Assistant\n", style="white")
        menu_text.append("   Ask AI about stocks & market (requires API key)\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[7] Watchlist\n", style="white")
        menu_text.append("   Manage your favorite stocks\n")
        menu_text.append("[7a] Portfolio\n", style="bold yellow")
        menu_text.append("   Track your holdings, P/L, transaction history\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[8] Market Overview\n", style="white")
        menu_text.append("   View overall market sentiment & top movers\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[9] Advanced Scan\n", style="white")
        menu_text.append("   Custom criteria with detailed technical analysis\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[S] Short-Term Trading\n", style="bold green")
        menu_text.append("   1-7 days: Momentum, Accumulation, Breakout signals\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[T] Ticker Manager\n", style="white")
        menu_text.append("   Manage tickers, check IPOs, add custom stocks\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[I] IDX Market Data\n", style="white")
        menu_text.append("   IDX data: Stock summary, Index composition\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )
        menu_text.append("[0] Settings\n", style="white")
        menu_text.append("   Configure screening parameters & API keys\n")
        menu_text.append(
            "-----------------------------------------------\n", style="dim"
        )

        panel = Panel(
            Align.center(menu_text),
            title="[bold cyan]MAIN MENU[/bold cyan]",
            subtitle="[dim]Use arrow keys to navigate[/dim]",
            border_style="cyan",
            padding=(1, 4),
        )

        from rich import print

        print("\n")
        print(panel)

        ihsg_display = self._get_ihsg_display()
        console.print(f"\n{ihsg_display}\n")

        choices = [
            "[1] Quick Scan",
            "[2] Multi Screener",
            "[3] Stock Detail",
            "[4] Quick Quote",
            "[5] Top Movers",
            "[6] AI Assistant",
            "[7] Watchlist",
            "[8] Market Overview",
            "[9] Advanced Scan",
            "[S] Short-Term Trading (1-7 days)",
            "[T] Ticker Manager",
            "[I] IDX Market Data",
            "[0] Settings",
            "[X] Exit",
        ]

        selection = select("Choose an option:", choices=choices).ask()

        # Return just the key
        if "Quick Scan" in selection:
            return "quick_scan"
        elif "Multi" in selection:
            return "multi_screener"
        elif "Stock Detail" in selection:
            return "stock_detail"
        elif "Quick Quote" in selection:
            return "quick_quote"
        elif "Top Movers" in selection:
            return "top_movers"
        elif "AI" in selection:
            return "ai_assistant"
        elif "Watchlist" in selection:
            return "watchlist"
        elif "Portfolio" in selection:
            return "portfolio"
        elif "Market Overview" in selection:
            return "market_overview"
        elif "Advanced" in selection:
            return "advanced_scan"
        elif "Short-Term" in selection:
            return "short_term"
        elif "Ticker" in selection:
            return "ticker_manager"
        elif "IDX" in selection:
            return "idx_market"
        elif "Settings" in selection:
            return "settings"
        else:
            return "exit"
