"""
Quick Scan Module - Fast Stock Screening with Parallel Processing
"""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.columns import Columns
from rich.align import Align
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TaskProgressColumn,
)
from rich import print
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd


class QuickScan:
    """Quick stock screening with parallel processing"""

    def __init__(self):
        self.console = Console()

    def run(self):
        from data.data_provider import DataProvider
        from indicators.technical import TechnicalIndicators, ScreeningCriteria

        print("\n" + "=" * 60)
        print(
            "[bold cyan]QUICK SCAN - Uptrending Stocks with Good Volatility[/bold cyan]"
        )
        print("=" * 60)

        print("\n[dim]Select scan mode:[/dim]")
        print("  [1] Quick Scan (top 50 stocks, ~10 sec)")
        print("  [2] Full Scan (all 900+ stocks, ~60 sec)")

        choice = input("\n  Enter choice [1/2]: ").strip()

        if choice == "2":
            print("\n[dim]Loading all Indonesian stocks...[/dim]")
            tickers = DataProvider.get_all_indonesian_tickers()
        else:
            tickers = DataProvider.DEFAULT_TICKERS[:50]

        if not tickers:
            print("[bold red]No stocks to scan[/bold red]")
            return

        print(f"\n[bold cyan]Scanning {len(tickers)} stocks in parallel...[/bold cyan]")
        results = self._run_scan_parallel(tickers)

        if not results:
            print("[bold yellow]No stocks match the criteria[/bold yellow]")
            return

        self._display_results(results)

    def _run_scan_parallel(self, tickers: list) -> list:
        """Run parallel scan for faster results"""
        from data.data_provider import DataProvider
        from indicators.technical import TechnicalIndicators, ScreeningCriteria

        data_provider = DataProvider()
        indicators = TechnicalIndicators()
        criteria = ScreeningCriteria.default_uptrend()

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
        }

        results = []
        completed = 0
        total = len(tickers)

        def scan_single(ticker: str):
            try:
                df = data_provider.get_historical_data(ticker, period="3mo")
                if df is None or df.empty:
                    return None

                analysis = indicators.calculate_all(df, ticker)
                if analysis is None:
                    return None

                if criteria.matches(analysis):
                    matching = []
                    for name, crit in all_criteria.items():
                        if crit.matches(analysis):
                            matching.append(name)
                    return (analysis, matching)
            except:
                pass
            return None

        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = {executor.submit(scan_single, t): t for t in tickers}

            with Progress(
                SpinnerColumn(style="cyan"),
                TextColumn("[bold cyan]{task.description}[/bold cyan]"),
                BarColumn(bar_width=40, complete_style="cyan", finished_style="green"),
                TaskProgressColumn(),
                console=self.console,
            ) as progress:
                task = progress.add_task("Scanning stocks...", total=total)

                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        results.append(result)
                    completed += 1
                    progress.update(task, completed=completed)

        results.sort(key=lambda x: x[0].overall_score, reverse=True)
        return results

    def _display_results(self, results: list):
        if not results:
            print("\n[bold yellow]No stocks found matching criteria[/bold yellow]")
            return

        summary_text = Text()
        summary_text.append(
            f"Found [bold green]{len(results)}[/bold green] stocks matching criteria\n"
        )
        summary_text.append(f"Criteria: [cyan]Uptrend + Healthy Volatility[/cyan]\n")
        summary_text.append(
            f"Timestamp: [dim]{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}[/dim]"
        )

        print(
            Panel(
                Align.center(summary_text),
                title="[bold cyan]SCAN RESULTS[/bold cyan]",
                border_style="cyan",
                padding=(1, 2),
            )
        )

        table = Table(
            title="[bold cyan]Uptrending Stocks with Good Volatility[/bold cyan]",
            show_header=True,
            header_style="bold cyan",
            border_style="cyan",
            row_styles=["", "dim"],
            expand=True,
        )

        table.add_column("No.", justify="center", style="dim", width=4)
        table.add_column("Ticker", justify="center", style="bold yellow", width=8)
        table.add_column("Price", justify="right", style="green", width=10)
        table.add_column("Trend", justify="center", width=5)
        table.add_column("RSI", justify="center", width=5)
        table.add_column("Score", justify="center", width=5)
        table.add_column("Also Matches", width=30)

        for i, (result, matching) in enumerate(results[:20], 1):
            if result.overall_score >= 70:
                score_style = "bold green"
            elif result.overall_score >= 55:
                score_style = "cyan"
            elif result.overall_score >= 45:
                score_style = "yellow"
            else:
                score_style = "red"

            trend = (
                "+"
                if result.trend.value == "uptrend"
                else "-"
                if result.trend.value == "downtrend"
                else "="
            )

            other_matching = [m for m in matching if m != "Uptrend"]
            matching_str = (
                ", ".join(other_matching[:3]) if other_matching else "[dim]-[/dim]"
            )
            if len(other_matching) > 3:
                matching_str += f" +{len(other_matching) - 3}"

            table.add_row(
                str(i),
                f"[bold]{result.ticker}[/bold]",
                f"{result.current_price:,.0f}",
                trend,
                f"{result.rsi:.1f}",
                f"[{score_style}]{result.overall_score:.0f}[/{score_style}]",
                matching_str,
            )

        print("\n")
        print(table)

        if results:
            self._show_details(results[0][0])

    def _show_details(self, analysis):
        from indicators.technical import TechnicalIndicators

        indicator = TechnicalIndicators()
        signals = indicator.get_signals(analysis)

        details = Table(
            title=f"[bold cyan]Technical Analysis - {analysis.ticker}[/bold cyan]",
            show_header=False,
            border_style="cyan",
            pad_edge=False,
        )

        details.add_column("Metric", style="dim", width=20)
        details.add_column("Value", justify="right")

        details.add_row("Price", f"{analysis.current_price:,.0f}")
        details.add_row("SMA 20", f"{analysis.sma_20:,.0f}")
        details.add_row("SMA 50", f"{analysis.sma_50:,.0f}")
        details.add_row("SMA 200", f"{analysis.sma_200:,.0f}")
        details.add_row("RSI (14)", f"{analysis.rsi:.2f}")
        details.add_row("MACD", f"{analysis.macd:.4f}")
        details.add_row("MACD Signal", f"{analysis.macd_signal:.4f}")
        details.add_row("ATR %", f"{analysis.atr_percent:.2f}%")
        details.add_row("Volatility Rank", f"{analysis.volatility_rank:.1f}/100")
        details.add_row("Trend Score", f"{analysis.trend_score:.1f}/100")
        details.add_row("Overall Score", f"{analysis.overall_score:.1f}/100")

        print("\n")
        print(
            Panel(details, title="[bold cyan]DETAILS[/bold cyan]", border_style="cyan")
        )

        signal_table = Table(border_style="cyan", show_header=False)
        signal_table.add_column("Signal", style="dim")
        signal_table.add_column("Status")

        for signal_name, status in signals.items():
            signal_table.add_row(signal_name.upper(), status)

        print("\n")
        print(
            Panel(
                signal_table,
                title="[bold cyan]SIGNALS[/bold cyan]",
                border_style="cyan",
            )
        )
