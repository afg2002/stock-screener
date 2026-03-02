"""
Multi Screener - Multiple Stock Screening Strategies with Parallel Processing
"""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TaskProgressColumn,
)
from rich import print
from questionary import select
from typing import List, Dict, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed


class MultiScreener:
    """Multiple stock screening strategies with parallel processing"""

    SCREENER_TYPES = {
        "1": {
            "name": "Uptrend Scanner",
            "description": "Stocks in uptrend with good momentum",
            "criteria_func": "default_uptrend",
        },
        "2": {
            "name": "Value Investing",
            "description": "Undervalued stocks (low P/E, P/B)",
            "criteria_func": "value_investing",
        },
        "3": {
            "name": "Dividend Heroes",
            "description": "High dividend yield stocks",
            "criteria_func": "dividend_stocks",
        },
        "4": {
            "name": "Momentum/Gap Up",
            "description": "Strong recent performance",
            "criteria_func": "momentum",
        },
        "5": {
            "name": "Breakout",
            "description": "Breaking resistance levels",
            "criteria_func": "breakout",
        },
        "6": {
            "name": "Oversold Recovery",
            "description": "Oversold with recovery potential",
            "criteria_func": "oversold_recovery",
        },
        "7": {
            "name": "Golden Cross",
            "description": "SMA 50 crossing above SMA 200",
            "criteria_func": "golden_cross",
        },
        "8": {
            "name": "BSJP (Beli Sore Jual Pagi)",
            "description": "Day trading - buy afternoon sell morning",
            "criteria_func": "bsjp",
        },
        "9": {
            "name": "BPJS (Beli Pagi Jual Sore)",
            "description": "Day trading - buy morning sell afternoon",
            "criteria_func": "bpjs",
        },
        "10": {
            "name": "Intraday Momentum",
            "description": "High momentum for intraday trading",
            "criteria_func": "intraday_momentum",
        },
        "11": {
            "name": "Safe/Defensive",
            "description": "Low volatility, stable stocks",
            "criteria_func": "safe_defensive",
        },
        "12": {
            "name": "High Volume",
            "description": "Unusually high trading volume",
            "criteria_func": "high_volume",
        },
        "13": {
            "name": "Short-Term Momentum (1-7 days)",
            "description": "Stocks with momentum for short-term trading",
            "criteria_func": "short_term_momentum",
            "is_short_term": True,
        },
        "14": {
            "name": "Short-Term Accumulation",
            "description": "Detect bandar accumulation patterns",
            "criteria_func": "short_term_accumulation",
            "is_short_term": True,
        },
        "15": {
            "name": "Short-Term Breakout",
            "description": "Stocks near resistance with breakout potential",
            "criteria_func": "short_term_breakout",
            "is_short_term": True,
        },
        "16": {
            "name": "All-in-One Scanner",
            "description": "Combined: Uptrend + Momentum + Breakout + Value",
            "criteria_func": "all_in_one",
            "is_all_in_one": True,
        },
        "17": {
            "name": "Sector Rotation",
            "description": "Hot sectors & rotation patterns",
            "is_sector_scanner": True,
        },
        "18": {
            "name": "BSJP Scanner (Full)",
            "description": "Beli Sore Jual Pagi - intraday 1m data",
            "is_bsjp_scanner": True,
        },
        "19": {
            "name": "BPJS Scanner (Full)",
            "description": "Beli Pagi Jual Sore - intraday 1m data",
            "is_bpjs_scanner": True,
        },
    }

    def __init__(self):
        self.console = Console()

    def run(self):
        from data.data_provider import DataProvider
        from indicators.technical import TechnicalIndicators, ScreeningCriteria

        print("\n" + "=" * 60)
        print("[bold cyan]MULTI SCREENER - Choose Strategy[/bold cyan]")
        print("=" * 60)

        screener_choice = self._select_screener()
        if screener_choice is None:
            return

        screener_info = self.SCREENER_TYPES[screener_choice]

        # Handle short-term scanners differently
        if screener_info.get("is_short_term"):
            self._run_short_term_scan(screener_choice)
            return

        # Handle sector rotation scanner
        if screener_info.get("is_sector_scanner"):
            self._run_sector_scan()
            return

        # Handle BSJP scanner (full intraday analysis)
        if screener_info.get("is_bsjp_scanner"):
            self._run_bsjp_scan()
            return

        # Handle BPJS scanner (full intraday analysis)
        if screener_info.get("is_bpjs_scanner"):
            self._run_bpjs_scan()
            return

        scan_all = self._ask_scan_all()

        if scan_all:
            print("\n[dim]Loading all Indonesian stocks...[/dim]")
            tickers = DataProvider.get_all_indonesian_tickers()
        else:
            tickers = DataProvider.DEFAULT_TICKERS[:50]

        print(f"\n[bold cyan]Running {screener_info['name']}...[/bold cyan]")

        criteria = getattr(ScreeningCriteria, screener_info["criteria_func"])()
        results = self._run_scan_parallel(tickers, criteria)

        if not results:
            print("[bold yellow]No stocks match the criteria[/bold yellow]")
            return

        self._display_results(results, screener_choice)

        if results:
            self._ask_ai_analysis(results[:5])

    def _run_short_term_scan(self, screener_choice: str):
        """Run short-term scanner with advanced scoring"""
        from screens.short_term import ShortTermScanner
        from data.data_provider import DataProvider

        screener_info = self.SCREENER_TYPES[screener_choice]
        print(f"\n[bold cyan]Running {screener_info['name']}...[/bold cyan]")

        scan_all = self._ask_scan_all()

        if scan_all:
            print("\n[dim]Loading all Indonesian stocks...[/dim]")
            tickers = DataProvider.get_all_indonesian_tickers()
        else:
            tickers = DataProvider.DEFAULT_TICKERS[:100]

        scanner = ShortTermScanner()
        results = scanner._run_parallel_scan(tickers)

        if not results:
            print("[bold yellow]No stocks match the criteria[/bold yellow]")
            return

        # Filter by short-term type
        if "Momentum" in screener_info["name"]:
            results = [r for r in results if r.momentum_score >= 60]
            results.sort(key=lambda x: x.momentum_score, reverse=True)
            score_type = "momentum_score"
        elif "Accumulation" in screener_info["name"]:
            results = [r for r in results if r.accumulation_score >= 60]
            results.sort(key=lambda x: x.accumulation_score, reverse=True)
            score_type = "accumulation_score"
        elif "Breakout" in screener_info["name"]:
            results = [r for r in results if r.breakout_score >= 60]
            results.sort(key=lambda x: x.breakout_score, reverse=True)
            score_type = "breakout_score"
        else:
            results.sort(key=lambda x: x.overall_score, reverse=True)
            score_type = "overall_score"

        self._display_short_term_results(results, screener_choice, score_type)

    def _run_sector_scan(self):
        """Run sector rotation scanner"""
        from screens.sector_scanner import SectorScanner

        print(f"\n[bold cyan]Running Sector Rotation Scanner...[/bold cyan]")

        scanner = SectorScanner()
        scanner.run()

    def _run_bsjp_scan(self):
        """Run full BSJP scanner with intraday 1m data"""
        from screens.bsjp_scanner import BSJPScanner

        print(
            f"\n[bold cyan]Running BSJP Scanner (Full Intraday Analysis)...[/bold cyan]"
        )

        scanner = BSJPScanner()
        scanner.run()

    def _run_bpjs_scan(self):
        """Run full BPJS scanner with intraday 1m data"""
        from screens.bpjs_scanner import BPJSScanner

        print(
            f"\n[bold cyan]Running BPJS Scanner (Full Intraday Analysis)...[/bold cyan]"
        )

        scanner = BPJSScanner()
        scanner.run()

    def _display_short_term_results(
        self, results, screener_choice: str, score_type: str
    ):
        """Display short-term scan results with entry/stop/target"""
        from rich.table import Table

        screener_info = self.SCREENER_TYPES[screener_choice]

        self.console.print(f"\n[bold green]Found {len(results)} signals[/bold green]\n")

        table = Table(
            title=f"[bold cyan]{screener_info['name']}[/bold cyan]",
            show_header=True,
            header_style="bold cyan",
            border_style="cyan",
            expand=True,
        )

        table.add_column("No.", style="dim", width=4)
        table.add_column("Ticker", style="bold yellow", width=8)
        table.add_column("Price", justify="right", width=10)
        table.add_column("Change", justify="right", width=8)
        table.add_column("Vol.Ratio", justify="right", width=9)
        table.add_column("RSI", justify="center", width=5)
        table.add_column("Score", justify="center", width=5)
        table.add_column("Signals", width=25)
        table.add_column("Entry/SL/TP", width=20)

        for i, r in enumerate(results[:25], 1):
            score = getattr(r, score_type)
            score_color = (
                "green" if score >= 70 else "cyan" if score >= 60 else "yellow"
            )

            change_str = f"{r.change_pct:+.2f}%"
            vol_str = f"{r.volume_ratio:.1f}x"
            signals_str = ", ".join(r.signals[:3])
            entry_str = f"{r.entry_price:,.0f}/{r.stop_loss:,.0f}/{r.target_price:,.0f}"

            table.add_row(
                str(i),
                r.ticker.replace(".JK", ""),
                f"{r.price:,.0f}",
                f"[green]{change_str}[/green]"
                if r.change_pct >= 0
                else f"[red]{change_str}[/red]",
                f"[cyan]{vol_str}[/cyan]" if r.volume_ratio > 1.5 else vol_str,
                f"{r.rsi:.0f}",
                f"[bold {score_color}]{score:.0f}[/bold {score_color}]",
                signals_str,
                entry_str,
            )

        self.console.print(table)

        # Show top picks
        self._show_top_picks(results[:3])

    def _show_top_picks(self, results):
        """Show detailed top picks"""
        if not results:
            return

        self.console.print("\n[bold cyan]TOP PICKS - Entry Recommendation[/bold cyan]")
        self.console.print("-" * 50)

        for i, r in enumerate(results, 1):
            self.console.print(f"\n[bold]{i}. {r.ticker.replace('.JK', '')}[/bold]")
            self.console.print(
                f"   Price: {r.price:,.0f} | Change: {r.change_pct:+.2f}%"
            )
            self.console.print(
                f"   Volume Ratio: {r.volume_ratio:.1f}x | RSI: {r.rsi:.1f}"
            )
            self.console.print(f"   [green]Entry: {r.entry_price:,.0f}[/green]")
            self.console.print(f"   [red]Stop Loss: {r.stop_loss:,.0f}[/red]")
            self.console.print(f"   [cyan]Target: {r.target_price:,.0f}[/cyan]")
            self.console.print(f"   Risk/Reward: 1:{r.risk_reward:.1f}")
            self.console.print(f"   Signals: {', '.join(r.signals)}")

    def _ask_ai_analysis_short_term(self, results):
        """Ask for AI analysis on short-term results"""
        from utils.ai_helper import AIAnalysisHelper

        helper = AIAnalysisHelper()
        helper.analyze_short_term_results(results)

    def _build_summary_prompt(self, results) -> str:
        """Build prompt for summary analysis"""
        prompt_parts = ["Analyze these short-term trading opportunities:\n"]

        for r in results:
            prompt_parts.append(f"""
{r.ticker}:
  Price: {r.price:,.0f} | RSI: {r.rsi:.1f} | Vol Ratio: {r.volume_ratio:.1f}x
  Entry: {r.entry_price:,.0f} | Stop Loss: {r.stop_loss:,.0f} | Target: {r.target_price:,.0f}
  Risk/Reward: 1:{r.risk_reward:.1f}
  Signals: {", ".join(r.signals)}
""")

        prompt_parts.append("\nProvide summary analysis in Indonesian (3-5 poin utama)")
        return "\n".join(prompt_parts)

    def _select_screener(self) -> Optional[str]:
        print("\n[bold cyan]SELECT SCREENER TYPE[/bold cyan]")
        print("-" * 40)

        choices = [
            f"{k}. {v['name']} - {v['description']}"
            for k, v in self.SCREENER_TYPES.items()
        ]

        try:
            answer = select(message="Choose screener:", choices=choices).ask()
            if answer:
                return answer.split(".")[0]
        except:
            pass
        return None

    def _ask_scan_all(self) -> bool:
        try:
            answer = select(
                message="Scan range:",
                choices=[
                    "Top 50 stocks (faster, ~15 sec)",
                    "All 900+ stocks (comprehensive, ~60 sec)",
                ],
            ).ask()
            return "All" in answer if answer else False
        except:
            return False

    def _run_scan_parallel(self, tickers, criteria):
        """Run parallel scan for faster results"""
        from data.data_provider import DataProvider
        from indicators.technical import TechnicalIndicators, ScreeningCriteria

        data_provider = DataProvider()
        indicators = TechnicalIndicators()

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

        results = []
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
                task = progress.add_task("Analyzing stocks...", total=total)

                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        results.append(result)
                    progress.update(task, advance=1)

        results.sort(key=lambda x: x[0].overall_score, reverse=True)
        return results

    def _display_results(self, results, screener_type):
        screener_info = self.SCREENER_TYPES[screener_type]

        summary = f"Found [bold green]{len(results)}[/bold green] stocks - {screener_info['name']}"
        print(f"\n{summary}\n")

        table = Table(
            title=f"[bold cyan]{screener_info['name']} Results[/bold cyan]",
            show_header=True,
            header_style="bold cyan",
            border_style="cyan",
            expand=True,
        )

        table.add_column("No.", width=4, style="dim")
        table.add_column("Ticker", width=8, style="bold yellow")
        table.add_column("Price", width=10, justify="right", style="green")
        table.add_column("Trend", width=6, justify="center")
        table.add_column("RSI", width=6, justify="center")
        table.add_column("Score", width=6, justify="center")
        table.add_column("Other Matching Criteria", width=35)

        for i, (result, matching) in enumerate(results[:25], 1):
            score_color = (
                "bold green"
                if result.overall_score >= 70
                else "cyan"
                if result.overall_score >= 55
                else "yellow"
                if result.overall_score >= 45
                else "red"
            )
            trend = (
                "+"
                if result.trend.value == "uptrend"
                else "-"
                if result.trend.value == "downtrend"
                else "="
            )

            current_screener = (
                screener_info["name"].split()[0] if screener_info["name"] else ""
            )
            other_matching = [m for m in matching if current_screener not in m]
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
                f"[{score_color}]{result.overall_score:.0f}[/{score_color}]",
                matching_str,
            )

        print(table)

    def _ask_ai_analysis(self, results):
        """Ask for AI analysis with multiple options including custom questions"""
        from questionary import select, text
        from rich.panel import Panel

        try:
            answer = select(
                message="AI Analysis Options:",
                choices=[
                    "Analyze each stock individually",
                    "Analyze all + summary",
                    "Custom question (ask anything)",
                    "Custom number (top N)",
                    "No thanks",
                ],
            ).ask()

            if "No" in answer or not answer:
                return

            from screens.ai_analysis import AIAnalysis

            ai = AIAnalysis()
            analyses = [r[0] for r in results]

            if "each" in answer:
                # Analyze each stock individually
                count = self._ask_number(
                    "How many stocks?", min_val=1, max_val=len(analyses), default=3
                )
                for stock in analyses[:count]:
                    ai.analyze_stocks([stock])

            elif "summary" in answer:
                # Generate summary of all stocks
                summary_prompt = self._build_scan_summary_prompt(analyses)
                self.console.print("\n[dim]Generating summary...[/dim]")
                response = ai.client.chat(
                    [{"role": "user", "content": summary_prompt}],
                    system_prompt=ai.system_prompt,
                )
                if response:
                    self.console.print(
                        Panel(response, title="AI Summary", border_style="green")
                    )

            elif "Custom question" in answer:
                # Free-form custom question
                self._custom_question_loop(analyses, ai)

            elif "Custom number" in answer:
                count = self._ask_number(
                    "How many stocks?", min_val=1, max_val=len(analyses), default=5
                )
                ai.analyze_stocks(analyses[:count])

        except Exception as e:
            self.console.print(f"[red]Error: {e}[/red]")

    def _custom_question_loop(self, analyses, ai):
        """Allow user to ask custom questions about scanned data"""
        from questionary import text
        from rich.panel import Panel

        self.console.print("\n[bold cyan]Custom Question Mode[/bold cyan]")
        self.console.print(
            "[dim]Ask anything about the scanned stocks. Type 'back' to exit.[/dim]"
        )

        # Build context for AI
        context = self._build_scan_context(analyses)

        while True:
            try:
                question = text("Your question:").ask()

                if not question or question.lower() in ["back", "exit", "quit", "done"]:
                    break

                # Build prompt with context + question
                full_prompt = f"""{context}

USER QUESTION: {question}

Answer the question based on the stock data provided above. Be specific and helpful."""

                self.console.print("\n[dim]Thinking...[/dim]")
                response = ai.client.chat(
                    [{"role": "user", "content": full_prompt}],
                    system_prompt=ai.system_prompt,
                )

                if response:
                    self.console.print(
                        Panel(response, title="AI Response", border_style="green")
                    )

            except KeyboardInterrupt:
                break
            except Exception as e:
                self.console.print(f"[red]Error: {e}[/red]")

    def _build_scan_context(self, analyses) -> str:
        """Build context string from scan results"""
        context_parts = ["SCAN RESULTS DATA:\n"]
        context_parts.append(f"Total stocks found: {len(analyses)}\n")
        context_parts.append("-" * 50)

        for i, stock in enumerate(analyses[:15], 1):  # Limit to 15 for context
            context_parts.append(f"""
{i}. {stock.ticker}
   Price: {stock.current_price:,.0f} IDR
   RSI: {stock.rsi:.1f}
   Trend Score: {stock.trend_score:.0f}/100
   Overall Score: {stock.overall_score:.0f}/100
   Trend: {stock.trend.value}
   SMA 20/50/200: {stock.sma_20:,.0f} / {stock.sma_50:,.0f} / {stock.sma_200:,.0f}
""")

        if len(analyses) > 15:
            context_parts.append(f"\n... and {len(analyses) - 15} more stocks")

        return "\n".join(context_parts)

    def _build_scan_summary_prompt(self, analyses) -> str:
        """Build prompt for summary analysis"""
        prompt_parts = ["Analyze these stock scan results and provide a summary:\n"]

        for stock in analyses[:10]:
            prompt_parts.append(f"""
{stock.ticker}:
  Price: {stock.current_price:,.0f} | RSI: {stock.rsi:.1f}
  Trend: {stock.trend.value} (Score: {stock.trend_score:.0f})
  Overall: {stock.overall_score:.0f}/100
  SMA: 20={stock.sma_20:,.0f}, 50={stock.sma_50:,.0f}, 200={stock.sma_200:,.0f}
""")

        prompt_parts.append("""
Provide:
1. Market overview from these results
2. Top 3 picks with reasoning
3. Risk assessment
4. Trading recommendations

Answer in Indonesian.""")
        return "\n".join(prompt_parts)

    def _ask_number(
        self, message: str, min_val: int, max_val: int, default: int
    ) -> int:
        """Ask user for a number within range"""
        from questionary import text

        try:
            answer = text(f"{message} ({min_val}-{max_val}):").ask()
            if answer:
                num = int(answer)
                return max(min_val, min(max_val, num))
        except:
            pass
        return default
