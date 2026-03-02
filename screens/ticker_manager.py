"""
Ticker Manager - Manage stock tickers and IPO tracking
"""

import os
import json
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print
from questionary import select, text


class TickerManager:
    """Manage stock tickers and IPO notifications"""

    def __init__(self):
        self.console = Console()

    def run(self):
        from data.data_provider import DataProvider

        self.console.print("\n" + "=" * 60)
        self.console.print("[bold cyan]TICKER MANAGER[/bold cyan]")
        self.console.print("=" * 60)

        while True:
            choices = [
                "View All Tickers",
                "Check for New IPOs",
                "Add Custom Ticker (Manual IPO)",
                "Remove Invalid Ticker",
                "Refresh Ticker List from IDX",
                "View Known Invalid Tickers",
                "Back to Main Menu",
            ]

            answer = select("Choose option:", choices=choices).ask()

            if not answer or "Back" in answer:
                return
            elif "View All" in answer:
                self._view_all_tickers()
            elif "Check for New IPOs" in answer:
                self._check_ipos()
            elif "Add Custom" in answer:
                self._add_custom_ticker()
            elif "Remove Invalid" in answer:
                self._remove_invalid_ticker()
            elif "Refresh" in answer:
                self._refresh_tickers()
            elif "View Known Invalid" in answer:
                self._view_invalid_tickers()

    def _view_all_tickers(self):
        from data.data_provider import DataProvider

        tickers = DataProvider.get_all_indonesian_tickers()

        self.console.print(f"\n[bold green]Total Tickers: {len(tickers)}[/bold green]")

        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("No.", style="dim", width=6)
        table.add_column("Ticker", style="yellow")

        for i, ticker in enumerate(tickers[:50], 1):
            table.add_row(str(i), ticker)

        if len(tickers) > 50:
            table.add_row("...", f"... and {len(tickers) - 50} more")

        self.console.print(table)

    def _check_ipos(self):
        from data.data_provider import DataProvider

        self.console.print(
            "\n[dim]Refreshing ticker list and checking for IPOs...[/dim]"
        )

        tickers = DataProvider.get_all_indonesian_tickers(force_refresh=True)
        new_ipos = DataProvider.check_for_new_ipos(tickers)

        if not new_ipos:
            self.console.print("\n[bold green]No new IPOs detected![/bold green]")
            self.console.print("[dim]All tickers are already known.[/dim]")
            return

        self.console.print(
            f"\n[bold green]NEW IPOs DETECTED ({len(new_ipos)}):[/bold green]"
        )

        table = Table(show_header=True, header_style="bold green")
        table.add_column("No.", style="dim", width=4)
        table.add_column("Ticker", style="bold yellow")
        table.add_column("Name", style="white")

        for i, ipo in enumerate(new_ipos, 1):
            table.add_row(str(i), ipo["ticker"], ipo.get("name", "Unknown"))

        self.console.print(table)

        DataProvider._save_known_tickers(set(tickers))

    def _add_custom_ticker(self):
        from data.data_provider import DataProvider

        self.console.print(
            "\n[bold cyan]Add Custom Ticker (for IPOs not yet in IDX data)[/bold cyan]"
        )
        self.console.print("[dim]Example: BREN, CUAN, AMMN[/dim]\n")

        ticker_input = text("Enter ticker symbol (4 letters):").ask()

        if not ticker_input or len(ticker_input) != 4 or not ticker_input.isalpha():
            self.console.print("[red]Invalid ticker. Must be 4 letters.[/red]")
            return

        ticker = ticker_input.upper()
        full_ticker = f"{ticker}.JK"

        # Check if already in invalid list
        if full_ticker in DataProvider.INVALID_TICKERS:
            self.console.print(
                f"[red]{full_ticker} is marked as invalid/delisted.[/red]"
            )
            return

        # Check if already exists in ticker list
        existing_tickers = DataProvider.get_all_indonesian_tickers()
        if full_ticker in existing_tickers:
            self.console.print(
                f"[yellow]{full_ticker} already exists in ticker list![/yellow]"
            )
            self.console.print("[dim]No need to add manually.[/dim]")
            return

        # Validate on IDX data
        self.console.print(f"\n[1/2] Checking IDX data for {full_ticker}...")
        idx_exists = self._check_idx_ticker(ticker)

        # Validate on Yahoo Finance
        self.console.print(f"[2/2] Validating {full_ticker} on Yahoo Finance...")
        yf_result = self._check_yahoo_finance(full_ticker)

        # Show validation results
        self.console.print("\n" + "-" * 40)
        self.console.print("[bold]Validation Results:[/bold]")
        self.console.print(
            f"  IDX Data: {'[green]Found[/green]' if idx_exists else '[red]Not Found[/red]'}"
        )
        self.console.print(
            f"  Yahoo Finance: {'[green]Available[/green]' if yf_result['valid'] else '[red]Not Available[/red]'}"
        )

        if yf_result["valid"]:
            self.console.print(f"  Name: {yf_result.get('name', 'Unknown')}")
            self.console.print(f"  Price: {yf_result.get('price', 0):,.0f} IDR")

        self.console.print("-" * 40)

        # Decision
        if yf_result["valid"]:
            # Yahoo Finance has it - add it (skip validation since we already did)
            result = DataProvider.add_custom_ticker(ticker, validate=False)
            self.console.print(
                f"\n[bold green]SUCCESS! {full_ticker} added to ticker list.[/bold green]"
            )
            self.console.print(f"[dim]Name: {yf_result.get('name', 'Unknown')}[/dim]")
        elif idx_exists:
            # IDX has it but Yahoo doesn't - pending
            self.console.print(
                f"\n[yellow]{full_ticker} exists on IDX but not yet available on Yahoo Finance.[/yellow]"
            )
            self.console.print(
                "[dim]This might be a very recent IPO. Try again in 1-2 days.[/dim]"
            )
            self.console.print(
                "[dim]Yahoo Finance typically updates within 24-48 hours after listing.[/dim]"
            )
        else:
            # Neither has it
            self.console.print(
                f"\n[red]{full_ticker} not found on IDX or Yahoo Finance.[/red]"
            )
            self.console.print("[dim]Possible reasons:[/dim]")
            self.console.print("[dim]  - Ticker symbol is incorrect[/dim]")
            self.console.print("[dim]  - IPO not yet announced/listed[/dim]")
            self.console.print("[dim]  - Stock has been delisted[/dim]")

    def _check_idx_ticker(self, ticker: str) -> bool:
        """Check if ticker exists in IDX data"""
        import requests
        from datetime import datetime, timedelta

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        today = datetime.now()
        for i in range(14):
            d = today - timedelta(days=i)
            date_str = d.strftime("%y%m%d")
            url = f"https://idxdata3.co.id/Download_Data/SecurityID/SecurityID{date_str}.csv"

            try:
                resp = requests.get(url, headers=headers, timeout=10)
                if resp.status_code == 200 and ticker in resp.text:
                    return True
            except:
                continue

        return False

    def _check_yahoo_finance(self, full_ticker: str) -> dict:
        """Check if ticker is available on Yahoo Finance"""
        import requests

        result = {"valid": False, "name": None, "price": 0}

        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{full_ticker}?interval=1d&range=1d"
            headers = {"User-Agent": "Mozilla/5.0"}
            resp = requests.get(url, headers=headers, timeout=10)

            if resp.status_code == 200:
                data = resp.json()
                chart_result = data.get("chart", {}).get("result")

                if chart_result and len(chart_result) > 0:
                    meta = chart_result[0].get("meta", {})
                    price = meta.get("regularMarketPrice", 0)

                    if price and price > 0:
                        result["valid"] = True
                        result["name"] = meta.get(
                            "shortName", meta.get("longName", "Unknown")
                        )
                        result["price"] = price
        except Exception as e:
            pass

        return result

    def _remove_invalid_ticker(self):
        from data.data_provider import DataProvider

        self.console.print("\n[bold cyan]Remove Invalid Ticker[/bold cyan]")
        self.console.print("[dim]Add a ticker to the invalid/delisted list[/dim]\n")

        ticker_input = text("Enter ticker symbol to mark as invalid:").ask()

        if not ticker_input:
            return

        ticker = ticker_input.upper()
        if not ticker.endswith(".JK"):
            ticker = f"{ticker}.JK"

        DataProvider.remove_invalid_ticker(ticker)
        self.console.print(f"\n[green]{ticker} has been added to invalid list.[/green]")

    def _refresh_tickers(self):
        from data.data_provider import DataProvider

        self.console.print("\n[dim]Refreshing ticker list from IDX...[/dim]")

        tickers = DataProvider.get_all_indonesian_tickers(force_refresh=True)

        self.console.print(
            f"\n[bold green]Refreshed! Total: {len(tickers)} tickers[/bold green]"
        )

    def _view_invalid_tickers(self):
        from data.data_provider import DataProvider

        invalid = DataProvider.INVALID_TICKERS

        self.console.print(
            f"\n[bold red]Known Invalid/Delisted Tickers: {len(invalid)}[/bold red]"
        )

        table = Table(show_header=True, header_style="bold red")
        table.add_column("No.", style="dim", width=4)
        table.add_column("Ticker", style="red")

        for i, ticker in enumerate(sorted(invalid), 1):
            table.add_row(str(i), ticker)

        self.console.print(table)
