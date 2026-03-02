"""
Watchlist Module - Manage Favorite Stocks
Includes Portfolio Integration
"""

import json
import os
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import print
from rich.prompt import Prompt
from questionary import select
from typing import List, Dict, Optional


class Watchlist:
    """Manage watchlist"""

    def __init__(self):
        self.console = Console()
        self.watchlist_file = "./watchlist.json"
        self.watchlist = self._load_watchlist()
        self.portfolio_file = "./portfolio.json"
        self.portfolio = self._load_portfolio()

    def _load_watchlist(self) -> list:
        """Load watchlist from file"""
        if os.path.exists(self.watchlist_file):
            try:
                with open(self.watchlist_file, "r") as f:
                    return json.load(f)
            except:
                return []
        return []

    def _save_watchlist(self):
        """Save watchlist to file"""
        with open(self.watchlist_file, "w") as f:
            json.dump(self.watchlist, f, indent=2)

    def _load_portfolio(self) -> dict:
        """Load portfolio from file"""
        if os.path.exists(self.portfolio_file):
            try:
                with open(self.portfolio_file, "r") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def get_watchlist(self) -> List[str]:
        """Get watchlist tickers"""
        return self.watchlist

    def get_portfolio(self) -> dict:
        """Get portfolio"""
        return self.portfolio

    def run(self):
        """Show watchlist menu"""
        print("\n" + "=" * 60)
        print("[bold cyan]⭐ WATCHLIST MANAGER[/bold cyan]")
        print("=" * 60)

        while True:
            choices = [
                "👁️ View Watchlist",
                "➕ Add Stock",
                "🗑️ Remove Stock",
                "📊 Analyze All",
                "🤖 AI Analysis",
                "📋 Which Criteria Match?",
                "⬅️ Back to Main Menu",
            ]

            selection = select("Choose an option:", choices=choices).ask()

            if not selection:
                return
            elif "View" in selection:
                self._view_watchlist()
            elif "Add" in selection:
                self._add_stock()
            elif "Remove" in selection:
                self._remove_stock()
            elif "Analyze" in selection and "AI" not in selection:
                self._analyze_watchlist()
            elif "AI" in selection:
                self._ai_analysis()
            elif "Criteria" in selection:
                self._show_matching_criteria()
            else:
                return

    def _view_watchlist(self):
        """View watchlist stocks with current prices and portfolio status"""
        if not self.watchlist:
            print("\n[bold yellow]Your watchlist is empty[/bold yellow]")
            print("[dim]Add stocks to monitor their performance[/dim]")
            return

        from data.data_provider import DataProvider
        from screens.portfolio import PortfolioManager

        print(f"\n[bold cyan]Your Watchlist ({len(self.watchlist)} stocks)[/bold cyan]")
        print("-" * 60)

        dp = DataProvider()
        pm = PortfolioManager()

        # Get current prices and portfolio
        current_prices = {}
        portfolio = pm.get_portfolio()

        table = Table(border_style="cyan")
        table.add_column("No.", width=4, style="dim")
        table.add_column("Ticker", style="bold yellow")
        table.add_column("Price", justify="right", style="green")
        table.add_column("Change", justify="right")
        table.add_column("Portfolio", justify="center")
        table.add_column("P/L", justify="right")

        for i, ticker in enumerate(self.watchlist, 1):
            ticker_clean = ticker.replace(".JK", "")
            try:
                info = dp.get_stock_info(ticker)
                if info:
                    price = info.get("price", 0)
                    prev = info.get("previous_close", 0)
                    change = ((price - prev) / prev * 100) if prev > 0 else 0

                    current_prices[ticker_clean] = price

                    change_str = f"+{change:.2f}%" if change >= 0 else f"{change:.2f}%"
                    change_color = "green" if change >= 0 else "red"

                    # Check portfolio
                    if ticker_clean in portfolio:
                        pos = portfolio[ticker_clean]
                        lots = pos["lots"]
                        avg_price = pos["avg_price"]
                        invest = lots * 100 * avg_price
                        current_value = lots * 100 * price
                        pnl = current_value - invest
                        pnl_pct = (pnl / invest * 100) if invest > 0 else 0

                        pnl_str = f"{pnl:,.0f} ({pnl_pct:+.1f}%)"
                        pnl_color = "green" if pnl >= 0 else "red"
                        portfolio_str = f"[yellow]{lots}L @ {avg_price:,.0f}[/yellow]"
                        pnl_display = f"[{pnl_color}]{pnl_str}[/{pnl_color}]"
                    else:
                        portfolio_str = "[dim]-[/dim]"
                        pnl_display = "[dim]-[/dim]"

                    table.add_row(
                        str(i),
                        ticker_clean,
                        f"{price:,.0f}",
                        f"[{change_color}]{change_str}[/{change_color}]",
                        portfolio_str,
                        pnl_display,
                    )
                else:
                    table.add_row(str(i), ticker_clean, "N/A", "N/A", "-", "-")
            except:
                table.add_row(str(i), ticker_clean, "Error", "-", "-", "-")

        print(table)

        # Summary
        if portfolio:
            from screens.portfolio import PortfolioManager

            pm = PortfolioManager()
            pnl_data = pm.calculate_pnl(current_prices)

            total_invest = sum(p["invest"] for p in pnl_data.values())
            total_value = sum(p["current_value"] for p in pnl_data.values())
            total_pnl = total_value - total_invest
            total_pnl_pct = (total_pnl / total_invest * 100) if total_invest > 0 else 0

            pnl_color = "green" if total_pnl >= 0 else "red"
            print(f"\n[bold]Portfolio Summary:[/bold]")
            print(f"  Total Invest: {total_invest:,.0f} | Value: {total_value:,.0f}")
            print(
                f"  Total P/L: [{pnl_color}]{total_pnl:,.0f} ({total_pnl_pct:+.1f}%)[/{pnl_color}]"
            )

    def _add_stock(self):
        """Add stock to watchlist with optional portfolio integration"""
        ticker = (
            Prompt.ask("\nEnter stock ticker (e.g., BBCA)", default="BBCA")
            .upper()
            .strip()
        )

        if not ticker.endswith(".JK"):
            ticker = ticker + ".JK"

        if ticker in self.watchlist:
            print(f"[yellow]{ticker} is already in your watchlist[/yellow]")
            return

        # Ask if user has bought this stock
        has_bought = select(
            f"Have you bought {ticker}?",
            choices=["Yes, add to portfolio", "No, just watchlist", "Cancel"],
        ).ask()

        if "Cancel" in has_bought or not has_bought:
            return
        elif "Yes" in has_bought:
            # Add to portfolio first
            try:
                lots = int(
                    Prompt.ask("Number of lots (1 lot = 100 shares)", default="10")
                )
                avg_price = float(Prompt.ask("Average purchase price", default="5000"))
                notes = Prompt.ask("Notes (optional)", default="").strip()

                from screens.portfolio import PortfolioManager

                pm = PortfolioManager()
                pm.add_position(ticker, lots, avg_price, notes)
                print(
                    f"[green]Added {ticker} to portfolio: {lots} lots @ {avg_price:,.0f}[/green]"
                )
            except ValueError:
                print("[red]Invalid input. Adding to watchlist only.[/red]")

        self.watchlist.append(ticker)
        self._save_watchlist()
        print(f"[green]Added {ticker} to watchlist[/green]")

    def _remove_stock(self):
        """Remove stock from watchlist"""
        if not self.watchlist:
            print("\n[yellow]Your watchlist is empty[/yellow]")
            return

        print("\n[bold cyan]Remove Stock[/bold cyan]")
        for i, ticker in enumerate(self.watchlist, 1):
            print(f"  {i}. {ticker}")

        try:
            choice = int(Prompt.ask("\nEnter stock number to remove")) - 1
            if 0 <= choice < len(self.watchlist):
                removed = self.watchlist.pop(choice)
                self._save_watchlist()
                print(f"[green]Removed {removed} from watchlist[/green]")
            else:
                print("[red]Invalid selection[/red]")
        except ValueError:
            print("[red]Please enter a valid number[/red]")

    def _analyze_watchlist(self):
        """Analyze all stocks in watchlist with matching criteria"""
        if not self.watchlist:
            print("\n[yellow]Your watchlist is empty[/yellow]")
            return

        from data.data_provider import DataProvider
        from indicators.technical import TechnicalIndicators, ScreeningCriteria
        from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

        print("\n[bold cyan]Analyzing Watchlist...[/bold cyan]")

        data_provider = DataProvider()
        indicators = TechnicalIndicators()
        results = []

        # All criteria types
        all_criteria = {
            "Uptrend": ScreeningCriteria.default_uptrend(),
            "Value": ScreeningCriteria.value_investing(),
            "Dividend": ScreeningCriteria.dividend_stocks(),
            "Momentum": ScreeningCriteria.momentum(),
            "Breakout": ScreeningCriteria.breakout(),
            "Oversold": ScreeningCriteria.oversold_recovery(),
            "Golden Cross": ScreeningCriteria.golden_cross(),
            "BSJP": ScreeningCriteria.bsjp(),
            "BPJS": ScreeningCriteria.bpjs(),
            "Intraday": ScreeningCriteria.intraday_momentum(),
            "Safe": ScreeningCriteria.safe_defensive(),
        }

        with Progress(
            SpinnerColumn(style="cyan"),
            TextColumn("[bold cyan]{task.description}[/bold cyan]"),
            BarColumn(bar_width=40),
            console=self.console,
        ) as progress:
            task = progress.add_task("Analyzing...", total=len(self.watchlist))

            for ticker in self.watchlist:
                try:
                    df = data_provider.get_historical_data(ticker, period="3mo")
                    if df is not None and not df.empty:
                        analysis = indicators.calculate_all(df, ticker)
                        if analysis:
                            # Find matching criteria
                            matching = []
                            for name, criteria in all_criteria.items():
                                if criteria.matches(analysis):
                                    matching.append(name)
                            results.append((analysis, matching))
                except:
                    pass
                progress.update(task, advance=1)

        if not results:
            print("[yellow]Could not analyze any stocks[/yellow]")
            return

        # Sort by overall score
        results.sort(key=lambda x: x[0].overall_score, reverse=True)

        # Display results
        table = Table(
            title="[bold cyan]Watchlist Analysis[/bold cyan]",
            show_header=True,
            header_style="bold cyan",
            border_style="cyan",
            expand=True,
        )

        table.add_column("Ticker", style="bold yellow", width=8)
        table.add_column("Price", justify="right", width=10)
        table.add_column("Trend", justify="center", width=6)
        table.add_column("RSI", justify="center", width=6)
        table.add_column("Score", justify="center", width=6)
        table.add_column("Matching Criteria", width=40)

        for result, matching in results:
            score_color = (
                "bold green"
                if result.overall_score >= 70
                else "cyan"
                if result.overall_score >= 55
                else "yellow"
                if result.overall_score >= 45
                else "red"
            )
            signal = (
                "BUY"
                if result.overall_score >= 55
                else "HOLD"
                if result.overall_score >= 45
                else "SELL"
            )
            trend = (
                "+"
                if result.trend.value == "uptrend"
                else "-"
                if result.trend.value == "downtrend"
                else "="
            )

            matching_str = ", ".join(matching) if matching else "[dim]None[/dim]"

            table.add_row(
                result.ticker,
                f"{result.current_price:,.0f}",
                trend,
                f"{result.rsi:.1f}",
                f"[{score_color}]{result.overall_score:.0f}[/{score_color}]",
                matching_str,
            )

        print("\n")
        print(table)

    def _ai_analysis(self):
        """AI analysis for watchlist"""
        if not self.watchlist:
            print("\n[yellow]Your watchlist is empty[/yellow]")
            return

        from screens.ai_analysis import AIAnalysis
        from data.data_provider import DataProvider
        from indicators.technical import TechnicalIndicators

        ai = AIAnalysis()
        if not ai.check_api_key():
            return

        print("\n[bold cyan]AI Watchlist Analysis[/bold cyan]")
        print("-" * 40)

        choice = select(
            "Choose analysis type:",
            choices=[
                "Analyze Each Stock",
                "Compare All Stocks",
                "Best Pick Recommendation",
                "Back",
            ],
        ).ask()

        if not choice or "Back" in choice:
            return

        data_provider = DataProvider()
        indicators = TechnicalIndicators()
        analyses = []

        # Collect data
        print("\n[cyan]Collecting stock data...[/cyan]")
        for ticker in self.watchlist:
            try:
                df = data_provider.get_historical_data(ticker, period="3mo")
                if df is not None and not df.empty:
                    analysis = indicators.calculate_all(df, ticker)
                    if analysis:
                        analyses.append(analysis)
            except:
                pass

        if not analyses:
            print("[red]Could not analyze any stocks[/red]")
            return

        if "Each" in choice:
            ai.analyze_stocks(analyses[:5])

        elif "Compare" in choice:
            comparison = ai.compare_stocks(analyses)
            if comparison:
                print("\n")
                print(
                    Panel(
                        comparison,
                        title="[bold green]AI Comparison[/bold green]",
                        border_style="green",
                        padding=(1, 2),
                    )
                )

        elif "Best" in choice:
            analyses.sort(key=lambda x: x.overall_score, reverse=True)
            top_3 = analyses[:3]

            prompt = f"""Berdasarkan saham terbaik dari watchlist saya, mana yang PALING BAGUS dan kenapa?

Top 3 by Technical Score:
1. {top_3[0].ticker}: Score {top_3[0].overall_score:.0f}, RSI {top_3[0].rsi:.1f}, Trend {top_3[0].trend.value}
2. {top_3[1].ticker}: Score {top_3[1].overall_score:.0f}, RSI {top_3[1].rsi:.1f}, Trend {top_3[1].trend.value}
3. {top_3[2].ticker}: Score {top_3[2].overall_score:.0f}, RSI {top_3[2].rsi:.1f}, Trend {top_3[2].trend.value}

Berikan rekomendasi singkat (2-3 kalimat) dalam bahasa Indonesia."""

            import sys

            print("\n[bold green]Best Pick Recommendation[/bold green]")
            print("[dim]" + "-" * 50 + "[/dim]\n")

            response = ai.client.chat(
                [{"role": "user", "content": prompt}], system_prompt=ai.system_prompt
            )
            if response:
                print(response)
            print()

    def _show_matching_criteria(self):
        """Show which criteria each stock matches"""
        if not self.watchlist:
            print("\n[yellow]Your watchlist is empty[/yellow]")
            return

        from data.data_provider import DataProvider
        from indicators.technical import TechnicalIndicators, ScreeningCriteria
        from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

        print("\n[bold cyan]Which Criteria Does Each Stock Match?[/bold cyan]")

        data_provider = DataProvider()
        indicators = TechnicalIndicators()

        # All criteria
        all_criteria = {
            "Uptrend": ScreeningCriteria.default_uptrend(),
            "Value": ScreeningCriteria.value_investing(),
            "Dividend": ScreeningCriteria.dividend_stocks(),
            "Momentum": ScreeningCriteria.momentum(),
            "Breakout": ScreeningCriteria.breakout(),
            "Oversold": ScreeningCriteria.oversold_recovery(),
            "Golden Cross": ScreeningCriteria.golden_cross(),
            "BSJP": ScreeningCriteria.bsjp(),
            "BPJS": ScreeningCriteria.bpjs(),
            "Intraday": ScreeningCriteria.intraday_momentum(),
            "Safe": ScreeningCriteria.safe_defensive(),
        }

        results = {}

        for ticker in self.watchlist:
            try:
                df = data_provider.get_historical_data(ticker, period="3mo")
                if df is not None and not df.empty:
                    analysis = indicators.calculate_all(df, ticker)
                    if analysis:
                        matching = []
                        for name, criteria in all_criteria.items():
                            if criteria.matches(analysis):
                                matching.append(name)
                        results[ticker] = {
                            "analysis": analysis,
                            "matching": matching,
                        }
            except:
                pass

        if not results:
            print("[yellow]Could not analyze any stocks[/yellow]")
            return

        # Display results
        for ticker, data in results.items():
            analysis = data["analysis"]
            matching = data["matching"]

            print(f"\n[bold yellow]{ticker}[/bold yellow]")
            print(
                f"  Price: {analysis.current_price:,.0f} | RSI: {analysis.rsi:.1f} | Score: {analysis.overall_score:.0f}"
            )

            if matching:
                print(f"  [green]Matches: {', '.join(matching)}[/green]")
            else:
                print(f"  [dim]No criteria matched[/dim]")

        # Summary: which stocks match each criteria
        print("\n" + "=" * 60)
        print("[bold cyan]Summary by Criteria[/bold cyan]")
        print("-" * 40)

        for criteria_name in all_criteria.keys():
            matching_stocks = [
                t for t, d in results.items() if criteria_name in d["matching"]
            ]
            if matching_stocks:
                print(
                    f"[bold]{criteria_name}:[/bold] {', '.join([t.replace('.JK', '') for t in matching_stocks])}"
                )
