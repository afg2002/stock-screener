"""
Portfolio Manager - Track your stock portfolio
Features:
- Add stocks with purchase price and lots
- Track profit/loss
- Transaction history
- Integrated with watchlist
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print
from rich.prompt import Prompt
from questionary import select, confirm


class PortfolioManager:
    """Manage stock portfolio with transaction history"""

    def __init__(self):
        self.console = Console()
        self.portfolio_file = "./portfolio.json"
        self.history_file = "./portfolio_history.json"
        self.portfolio = self._load_portfolio()
        self.history = self._load_history()

    def _load_portfolio(self) -> dict:
        """Load portfolio from file"""
        if os.path.exists(self.portfolio_file):
            try:
                with open(self.portfolio_file, "r") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def _save_portfolio(self):
        """Save portfolio to file"""
        with open(self.portfolio_file, "w") as f:
            json.dump(self.portfolio, f, indent=2)

    def _load_history(self) -> List[dict]:
        """Load transaction history from file"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, "r") as f:
                    return json.load(f)
            except:
                return []
        return []

    def _save_history(self):
        """Save history to file"""
        with open(self.history_file, "w") as f:
            json.dump(self.history, f, indent=2)

    def _add_history(self, action: str, ticker: str, data: dict):
        """Add transaction to history"""
        entry = {
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "action": action,
            "ticker": ticker,
            **data,
        }
        self.history.insert(0, entry)  # Add to beginning (most recent first)
        self._save_history()

    def add_position(
        self, ticker: str, lots: int, avg_price: float, notes: str = ""
    ) -> bool:
        """Add or update a position"""
        ticker = ticker.upper().replace(".JK", "")

        if ticker in self.portfolio:
            # Update existing position - calculate new average
            old_lots = self.portfolio[ticker]["lots"]
            old_avg = self.portfolio[ticker]["avg_price"]
            total_lots = old_lots + lots
            new_avg = ((old_lots * old_avg) + (lots * avg_price)) / total_lots

            self.portfolio[ticker] = {
                "lots": total_lots,
                "avg_price": new_avg,
                "updated": datetime.now().strftime("%Y-%m-%d"),
                "notes": notes,
            }

            self._add_history(
                "UPDATE",
                ticker,
                {
                    "lots": lots,
                    "avg_price": avg_price,
                    "new_lots": total_lots,
                    "new_avg": new_avg,
                    "notes": notes,
                },
            )
        else:
            # New position
            self.portfolio[ticker] = {
                "lots": lots,
                "avg_price": avg_price,
                "added": datetime.now().strftime("%Y-%m-%d"),
                "updated": datetime.now().strftime("%Y-%m-%d"),
                "notes": notes,
            }

            self._add_history(
                "BUY", ticker, {"lots": lots, "avg_price": avg_price, "notes": notes}
            )

        self._save_portfolio()
        return True

    def remove_position(self, ticker: str) -> bool:
        """Remove a position from portfolio"""
        ticker = ticker.upper().replace(".JK", "")

        if ticker in self.portfolio:
            lots = self.portfolio[ticker]["lots"]
            avg_price = self.portfolio[ticker]["avg_price"]

            del self.portfolio[ticker]
            self._save_portfolio()

            self._add_history(
                "SELL",
                ticker,
                {"lots": lots, "avg_price": avg_price, "notes": "Position closed"},
            )
            return True

        return False

    def update_position(
        self, ticker: str, lots: int = None, avg_price: float = None, notes: str = ""
    ) -> bool:
        """Update position details"""
        ticker = ticker.upper().replace(".JK", "")

        if ticker not in self.portfolio:
            return False

        if lots is not None:
            self.portfolio[ticker]["lots"] = lots
        if avg_price is not None:
            self.portfolio[ticker]["avg_price"] = avg_price
        if notes:
            self.portfolio[ticker]["notes"] = notes

        self.portfolio[ticker]["updated"] = datetime.now().strftime("%Y-%m-%d")
        self._save_portfolio()

        self._add_history(
            "UPDATE", ticker, {"lots": lots, "avg_price": avg_price, "notes": notes}
        )
        return True

    def get_portfolio(self) -> dict:
        """Get all positions"""
        return self.portfolio

    def get_position(self, ticker: str) -> Optional[dict]:
        """Get position for a ticker"""
        ticker = ticker.upper().replace(".JK", "")
        return self.portfolio.get(ticker)

    def get_history(self, ticker: str = None, limit: int = 20) -> List[dict]:
        """Get transaction history"""
        if ticker:
            ticker = ticker.upper().replace(".JK", "")
            return [h for h in self.history if h.get("ticker", "").upper() == ticker][
                :limit
            ]
        return self.history[:limit]

    def calculate_pnl(self, current_prices: dict) -> dict:
        """Calculate profit/loss for portfolio"""
        results = {}

        for ticker, pos in self.portfolio.items():
            lots = pos["lots"]
            avg_price = pos["avg_price"]
            current_price = current_prices.get(ticker, 0)

            if current_price > 0:
                invest = lots * 100 * avg_price
                current_value = lots * 100 * current_price
                pnl = current_value - invest
                pnl_pct = (pnl / invest * 100) if invest > 0 else 0

                results[ticker] = {
                    "lots": lots,
                    "avg_price": avg_price,
                    "current_price": current_price,
                    "invest": invest,
                    "current_value": current_value,
                    "pnl": pnl,
                    "pnl_pct": pnl_pct,
                }

        return results

    def run(self):
        """Show portfolio menu"""
        print("\n" + "=" * 60)
        print("[bold cyan]PORTFOLIO MANAGER[/bold cyan]")
        print("=" * 60)

        while True:
            choices = [
                "View Portfolio",
                "Add/Update Position",
                "Remove Position",
                "View History",
                "Add from Watchlist",
                "Back to Main Menu",
            ]

            selection = select("Choose:", choices=choices).ask()

            if not selection:
                return
            elif "View" in selection and "History" not in selection:
                self._view_portfolio()
            elif "Add" in selection and "Watchlist" not in selection:
                self._add_position()
            elif "Remove" in selection:
                self._remove_position()
            elif "History" in selection:
                self._view_history()
            elif "Watchlist" in selection:
                self._add_from_watchlist()
            else:
                return

    def _view_portfolio(self):
        """View portfolio with current prices and P/L"""
        if not self.portfolio:
            print("\n[bold yellow]Your portfolio is empty[/bold yellow]")
            return

        from data.data_provider import DataProvider

        dp = DataProvider()

        print("\n[bold cyan]Your Portfolio[/bold cyan]")
        print("-" * 60)

        # Get current prices
        current_prices = {}
        for ticker in self.portfolio.keys():
            info = dp.get_stock_info(ticker + ".JK")
            if info:
                current_prices[ticker] = info.get("price", 0)

        pnl_data = self.calculate_pnl(current_prices)

        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Ticker", style="bold yellow")
        table.add_column("Lots", justify="right")
        table.add_column("Avg Price", justify="right")
        table.add_column("Current", justify="right")
        table.add_column("Invest", justify="right")
        table.add_column("Value", justify="right")
        table.add_column("P/L", justify="right")
        table.add_column("P/L %", justify="right")

        total_invest = 0
        total_value = 0
        total_pnl = 0

        for ticker in self.portfolio.keys():
            if ticker in pnl_data:
                p = pnl_data[ticker]
                pnl_color = "green" if p["pnl"] >= 0 else "red"
                pnl_str = f"{p['pnl']:,.0f}"
                pnl_pct_str = f"{p['pnl_pct']:+.1f}%"

                table.add_row(
                    ticker,
                    str(p["lots"]),
                    f"{p['avg_price']:,.0f}",
                    f"{p['current_price']:,.0f}",
                    f"{p['invest']:,.0f}",
                    f"{p['current_value']:,.0f}",
                    f"[{pnl_color}]{pnl_str}[/{pnl_color}]",
                    f"[{pnl_color}]{pnl_pct_str}[/{pnl_color}]",
                )

                total_invest += p["invest"]
                total_value += p["current_value"]
                total_pnl += p["pnl"]

        print(table)

        # Summary
        total_pnl_pct = (total_pnl / total_invest * 100) if total_invest > 0 else 0
        pnl_color = "green" if total_pnl >= 0 else "red"

        print(f"\n[bold]Total Investment:[/bold] {total_invest:,.0f}")
        print(f"[bold]Total Value:[/bold] {total_value:,.0f}")
        print(
            f"[bold]Total P/L:[/bold] [{pnl_color}]{total_pnl:,.0f} ({total_pnl_pct:+.1f}%)[/{pnl_color}]"
        )

    def _add_position(self):
        """Add or update a position"""
        ticker = Prompt.ask("Enter ticker (e.g., BBCA)", default="BBCA").upper().strip()

        try:
            lots = int(Prompt.ask("Number of lots (1 lot = 100 shares)", default="10"))
            avg_price = float(Prompt.ask("Average purchase price", default="5000"))
            notes = Prompt.ask("Notes (optional)", default="").strip()

            if self.add_position(ticker, lots, avg_price, notes):
                print(f"[green]Position added/updated for {ticker}[/green]")
        except ValueError:
            print("[red]Invalid input. Please enter numbers for lots and price.[/red]")

    def _remove_position(self):
        """Remove a position"""
        if not self.portfolio:
            print("\n[bold yellow]Portfolio is empty[/bold yellow]")
            return

        choices = [
            f"{t} ({p['lots']} lots @ {p['avg_price']:,.0f})"
            for t, p in self.portfolio.items()
        ]

        selection = select("Select position to remove:", choices=choices).ask()

        if selection:
            ticker = selection.split("(")[0].strip()
            if confirm(f"Remove {ticker} from portfolio?").ask():
                if self.remove_position(ticker):
                    print(f"[green]Removed {ticker} from portfolio[/green]")

    def _view_history(self):
        """View transaction history"""
        if not self.history:
            print("\n[bold yellow]No transaction history[/bold yellow]")
            return

        ticker_filter = None
        if confirm("Filter by ticker?").ask():
            ticker_filter = Prompt.ask("Enter ticker").upper().strip()

        history = self.get_history(ticker_filter, limit=30)

        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Date", style="dim")
        table.add_column("Action")
        table.add_column("Ticker", style="yellow")
        table.add_column("Lots", justify="right")
        table.add_column("Price", justify="right")
        table.add_column("Notes")

        for h in history:
            action_color = "green" if h["action"] in ("BUY", "UPDATE") else "red"

            table.add_row(
                h.get("date", "")[:10],
                f"[{action_color}]{h['action']}[/{action_color}]",
                h.get("ticker", ""),
                str(h.get("lots", "-")),
                f"{h.get('avg_price', '-'):,.0f}" if h.get("avg_price") else "-",
                h.get("notes", ""),
            )

        print("\n[bold cyan]Transaction History[/bold cyan]")
        print(table)

    def _add_from_watchlist(self):
        """Add stocks from watchlist to portfolio"""
        from screens.watchlist import Watchlist

        wl = Watchlist()
        watchlist = wl.get_watchlist()

        if not watchlist:
            print("\n[bold yellow]Watchlist is empty[/bold yellow]")
            return

        # Show watchlist with option to add to portfolio
        print("\n[bold cyan]Select stocks to add to portfolio:[/bold cyan]")

        from questionary import checkbox

        selected = checkbox(
            "Select stocks (space to toggle, enter to confirm):",
            choices=[t.replace(".JK", "") for t in watchlist],
        ).ask()

        if not selected:
            return

        for ticker in selected:
            ticker = ticker + ".JK"

            # Check if already in portfolio
            existing = self.get_position(ticker)
            if existing:
                print(
                    f"\n[yellow]{ticker} already in portfolio: {existing['lots']} lots @ {existing['avg_price']:,.0f}[/yellow]"
                )

                if confirm("Update position?").ask():
                    try:
                        lots = int(Prompt.ask("Additional lots", default="10"))
                        avg_price = float(Prompt.ask("Average price", default="5000"))
                        self.add_position(ticker, lots, avg_price)
                        print(f"[green]Updated {ticker}[/green]")
                    except:
                        pass
            else:
                print(f"\n[bold]Adding {ticker} to portfolio[/bold]")
                try:
                    lots = int(Prompt.ask("Number of lots", default="10"))
                    avg_price = float(Prompt.ask("Purchase price", default="5000"))
                    notes = Prompt.ask("Notes (optional)", default="").strip()
                    self.add_position(ticker, lots, avg_price, notes)
                    print(f"[green]Added {ticker} to portfolio[/green]")
                except ValueError:
                    print("[red]Invalid input[/red]")


def get_portfolio_manager() -> PortfolioManager:
    """Get portfolio manager instance"""
    return PortfolioManager()


if __name__ == "__main__":
    pm = PortfolioManager()
    pm.run()
