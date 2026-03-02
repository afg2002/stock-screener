"""
Advanced Scan Module - Custom Stock Screening
"""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import print
from rich.prompt import Prompt
from questionary import prompt, select, text


class AdvancedScan:
    """Advanced stock screening with custom criteria"""

    def __init__(self):
        self.console = Console()

    def run(self):
        """Run advanced scan"""
        from data.data_provider import DataProvider
        from indicators.technical import TechnicalIndicators, ScreeningCriteria

        print("\n" + "=" * 60)
        print("[bold cyan]⚙️ ADVANCED SCAN - Custom Criteria[/bold cyan]")
        print("=" * 60)

        # Get custom criteria
        criteria = self._get_custom_criteria()

        if criteria is None:
            return

        # Get scan options
        self._get_scan_options()

        # Run scan
        print("\n[bold cyan]⚡ Running advanced scan...[/bold cyan]")

        data_provider = DataProvider()
        indicators = TechnicalIndicators()

        # Get tickers
        tickers = data_provider.DEFAULT_TICKERS

        # Run scan with progress
        results = self._run_scan(data_provider, indicators, criteria, tickers)

        if not results:
            print("[bold yellow]⚠️  No stocks match your criteria[/bold yellow]")
            return

        # Display results
        self._display_results(results)

    def _get_custom_criteria(self):
        """Get custom screening criteria from user"""
        print("\n[bold cyan]📋 SET CUSTOM CRITERIA[/bold cyan]")
        print("-" * 40)

        try:
            questions = [
                text(
                    "min_trend_score",
                    message="Minimum Trend Score (0-100)",
                    default="50",
                ),
                text(
                    "max_trend_score",
                    message="Maximum Trend Score (0-100)",
                    default="100",
                ),
                text("min_rsi", message="Minimum RSI (0-100)", default="30"),
                text("max_rsi", message="Maximum RSI (0-100)", default="70"),
                text(
                    "min_volatility",
                    message="Minimum Volatility Rank (0-100)",
                    default="30",
                ),
                text(
                    "max_volatility",
                    message="Maximum Volatility Rank (0-100)",
                    default="100",
                ),
                text(
                    "min_overall_score",
                    message="Minimum Overall Score (0-100)",
                    default="50",
                ),
                select(
                    "trend_direction",
                    message="Trend Direction",
                    choices=["any", "uptrend", "downtrend"],
                    default="any",
                ),
            ]

            answers = prompt(questions)

            if answers is None:
                return None

            from indicators.technical import ScreeningCriteria

            return ScreeningCriteria(
                min_trend_score=int(answers["min_trend_score"]),
                max_trend_score=int(answers["max_trend_score"]),
                min_rsi=float(answers["min_rsi"]),
                max_rsi=float(answers["max_rsi"]),
                min_volatility=float(answers["min_volatility"]),
                max_volatility=float(answers["max_volatility"]),
                min_overall_score=float(answers["min_overall_score"]),
                trend_direction=answers["trend_direction"],
            )
        except Exception as e:
            print(f"[bold yellow]⚠️  Using default criteria ({e})[/bold yellow]")
            from indicators.technical import ScreeningCriteria

            return ScreeningCriteria.default_uptrend()

    def _get_scan_options(self):
        """Get additional scan options"""
        print("\n[bold cyan]⚡ SCAN OPTIONS[/bold cyan]")
        print("-" * 40)

        # Options are stored in settings
        return {
            "show_sma_alignment": True,
            "show_macd": True,
            "show_volatility": True,
            "export_csv": False,
        }

    def _run_scan(self, data_provider, indicators, criteria, tickers):
        """Run the scan"""
        from rich.progress import (
            Progress,
            SpinnerColumn,
            TextColumn,
            BarColumn,
            TaskProgressColumn,
        )
        from indicators.technical import ScreeningCriteria

        results = []

        with Progress(
            SpinnerColumn(style="cyan"),
            TextColumn("[bold cyan]{task.description}[/bold cyan]"),
            BarColumn(bar_width=40, complete_style="cyan", finished_style="green"),
            TaskProgressColumn(),
            console=self.console,
        ) as progress:
            task = progress.add_task("Analyzing stocks...", total=len(tickers))

            for ticker in tickers:
                try:
                    df = data_provider.get_historical_data(ticker, period="6mo")

                    if df is None or df.empty:
                        progress.update(task, advance=1)
                        continue

                    analysis = indicators.calculate_all(df, ticker)

                    if analysis is None:
                        progress.update(task, advance=1)
                        continue

                    if criteria.matches(analysis):
                        results.append(analysis)

                except Exception:
                    pass

                progress.update(task, advance=1)

        results.sort(key=lambda x: x.overall_score, reverse=True)
        return results

    def _display_results(self, results):
        """Display results with detailed view"""
        # Summary
        summary = f"Found [bold green]{len(results)}[/bold green] stocks matching your criteria"
        print(f"\n{summary}\n")

        # Create detailed table
        table = Table(
            title="[bold cyan]📊 Advanced Scan Results[/bold cyan]",
            show_header=True,
            header_style="bold cyan",
            border_style="cyan",
            expand=True,
        )

        table.add_column("No.", width=4, style="dim")
        table.add_column("Ticker", width=10, style="bold yellow")
        table.add_column("Price", width=10, justify="right", style="green")
        table.add_column("Trend", width=10, justify="center")
        table.add_column("RSI", width=8, justify="center")
        table.add_column("MACD", width=8, justify="center")
        table.add_column("Vol%", width=8, justify="center")
        table.add_column("BB Width", width=10, justify="center")
        table.add_column("Score", width=8, justify="center")
        table.add_column("Signal", width=12, justify="center")

        for i, result in enumerate(results[:20], 1):
            # Color based on score
            if result.overall_score >= 70:
                score_color = "bold green"
                signal = "🟢 BUY"
            elif result.overall_score >= 55:
                score_color = "cyan"
                signal = "🟢 BUY"
            elif result.overall_score >= 45:
                score_color = "yellow"
                signal = "🟡 HOLD"
            else:
                score_color = "red"
                signal = "🔴 SELL"

            # MACD
            macd = "🟢" if result.macd_histogram > 0 else "🔴"

            # Trend
            trend_icons = {"uptrend": "📈", "downtrend": "📉", "sideways": "➡️"}
            trend = trend_icons.get(result.trend.value, "➡️")

            table.add_row(
                str(i),
                f"[bold]{result.ticker}[/bold]",
                f"{result.current_price:,.0f}",
                trend,
                f"{result.rsi:.1f}",
                macd,
                f"{result.atr_percent:.1f}%",
                f"{result.bollinger_width:.1f}%",
                f"[{score_color}]{result.overall_score:.0f}[/{score_color}]",
                signal,
            )

        print(table)

        # Detailed analysis for top 3
        if results:
            print("\n")
            print("[bold cyan]📈 TOP 3 DETAILED ANALYSIS[/bold cyan]")
            print("=" * 60)

            for i, result in enumerate(results[:3], 1):
                self._print_detailed_analysis(result, i)

    def _print_detailed_analysis(self, analysis, rank):
        """Print detailed analysis"""
        from indicators.technical import TechnicalIndicators

        ind = TechnicalIndicators()
        signals = ind.get_signals(analysis)

        print(f"\n[bold yellow]#{rank} {analysis.ticker}[/bold yellow]")
        print("-" * 40)

        # Price info
        print(f"  Price: [green]{analysis.current_price:,.0f}[/green]")
        print(
            f"  SMA 20: {analysis.sma_20:,.0f} | SMA 50: {analysis.sma_50:,.0f} | SMA 200: {analysis.sma_200:,.0f}"
        )
        print(f"  RSI (14): {analysis.rsi:.2f}")
        print(
            f"  MACD: {analysis.macd:.4f} | Signal: {analysis.macd_signal:.4f} | Hist: {analysis.macd_histogram:.4f}"
        )
        print(f"  ATR %: {analysis.atr_percent:.2f}%")
        print(
            f"  Bollinger: {analysis.bollinger_lower:,.0f} - {analysis.bollinger_upper:,.0f}"
        )
        print(f"  Volume: {analysis.volume:,.0f} | Avg: {analysis.volume_avg:,.0f}")

        # Scores
        print(f"\n  [bold]Scores:[/bold]")
        print(f"    Trend Score: [cyan]{analysis.trend_score:.1f}/100[/cyan]")
        print(f"    Volatility Rank: [cyan]{analysis.volatility_rank:.1f}/100[/cyan]")
        print(
            f"    Overall Score: [bold green]{analysis.overall_score:.1f}/100[/bold green]"
        )

        # Signals
        print(f"\n  [bold]Signals:[/bold]")
        for signal_name, status in signals.items():
            print(f"    {signal_name.upper()}: {status}")
