"""
AI Analysis Helpers - Standardized AI analysis options for all screens
"""

from typing import List, Optional
from rich.console import Console
from rich.panel import Panel
from questionary import select, text


class AIAnalysisHelper:
    """Standardized AI analysis options for all screens"""

    def __init__(self):
        self.console = Console()

    def ask_analysis_type(self, data_type: str = "stocks") -> Optional[str]:
        """Ask user how they want AI analysis"""
        choices = [
            "Analyze each stock individually",
            "Analyze all + summary",
            "Custom question (ask anything)",
            "Custom number (top N)",
            "No thanks",
        ]

        try:
            answer = select(f"AI Analysis Options:", choices=choices).ask()
            if "No" in answer or not answer:
                return None
            return answer
        except:
            return None

    def analyze_with_options(self, analyses: List, source: str = "scan"):
        """Run AI analysis with user-selected options"""
        answer = self.ask_analysis_type()

        if not answer:
            return

        from screens.ai_analysis import AIAnalysis

        ai = AIAnalysis()

        if "each" in answer:
            count = self._ask_number("How many stocks?", 1, len(analyses), 3)
            for stock in analyses[:count]:
                self._analyze_single(ai, stock)

        elif "summary" in answer:
            self._analyze_summary(ai, analyses)

        elif "Custom question" in answer:
            self._custom_question_loop(ai, analyses)

        elif "Custom number" in answer:
            count = self._ask_number("How many stocks?", 1, len(analyses), 5)
            for stock in analyses[:count]:
                self._analyze_single(ai, stock)

    def _analyze_single(self, ai, stock):
        """Analyze single stock"""
        ai.analyze_stocks([stock])

    def _analyze_summary(self, ai, analyses: List):
        """Generate summary of all analyses"""
        prompt = self._build_summary_prompt(analyses)
        self.console.print("\n[dim]Generating summary...[/dim]")
        response = ai.client.chat(
            [{"role": "user", "content": prompt}],
            system_prompt=ai.system_prompt,
        )
        if response:
            self.console.print(
                Panel(response, title="AI Summary", border_style="green")
            )

    def _custom_question_loop(self, ai, analyses: List):
        """Free-form custom questions about data"""
        self.console.print("\n[bold cyan]Custom Question Mode[/bold cyan]")
        self.console.print(
            "[dim]Ask anything about the data. Type 'back' to exit.[/dim]"
        )

        context = self._build_context(analyses)

        while True:
            try:
                question = text("Your question:").ask()

                if not question or question.lower() in ["back", "exit", "quit", "done"]:
                    break

                full_prompt = f"""{context}

USER QUESTION: {question}

Answer the question based on the stock data provided above. Be specific and helpful. Answer in Indonesian."""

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

    def _build_context(self, analyses: List) -> str:
        """Build context from analyses"""
        context_parts = ["STOCK DATA:\n"]
        context_parts.append(f"Total: {len(analyses)} stocks\n")
        context_parts.append("-" * 50)

        for i, stock in enumerate(analyses[:15], 1):
            # Handle both StockAnalysis and ShortTermSignal objects
            if hasattr(stock, "ticker"):
                ticker = stock.ticker
                price = getattr(stock, "current_price", getattr(stock, "price", 0))
                rsi = getattr(stock, "rsi", 0)
                trend_score = getattr(stock, "trend_score", 0)
                overall = getattr(stock, "overall_score", 0)
                trend = getattr(stock, "trend", None)
                trend_val = trend.value if hasattr(trend, "value") else str(trend)
                sma_20 = getattr(stock, "sma_20", 0)
                sma_50 = getattr(stock, "sma_50", 0)
                sma_200 = getattr(stock, "sma_200", 0)

                context_parts.append(f"""
{i}. {ticker}
   Price: {price:,.0f} IDR
   RSI: {rsi:.1f}
   Trend Score: {trend_score:.0f}/100
   Overall Score: {overall:.0f}/100
   Trend: {trend_val}
   SMA 20/50/200: {sma_20:,.0f} / {sma_50:,.0f} / {sma_200:,.0f}
""")

        if len(analyses) > 15:
            context_parts.append(f"\n... and {len(analyses) - 15} more stocks")

        return "\n".join(context_parts)

    def _build_summary_prompt(self, analyses: List) -> str:
        """Build summary prompt"""
        prompt_parts = ["Analyze these stocks and provide a summary:\n"]

        for stock in analyses[:10]:
            if hasattr(stock, "ticker"):
                ticker = stock.ticker
                price = getattr(stock, "current_price", getattr(stock, "price", 0))
                rsi = getattr(stock, "rsi", 0)
                trend_score = getattr(stock, "trend_score", 0)
                overall = getattr(stock, "overall_score", 0)
                trend = getattr(stock, "trend", None)
                trend_val = trend.value if hasattr(trend, "value") else str(trend)

                prompt_parts.append(f"""
{ticker}:
  Price: {price:,.0f} | RSI: {rsi:.1f}
  Trend: {trend_val} (Score: {trend_score:.0f})
  Overall: {overall:.0f}/100
""")

        prompt_parts.append("""
Provide:
1. Market overview
2. Top 3 picks with reasoning
3. Risk assessment
4. Trading recommendations

Answer in Indonesian.""")
        return "\n".join(prompt_parts)

    def _ask_number(
        self, message: str, min_val: int, max_val: int, default: int
    ) -> int:
        """Ask for number within range"""
        try:
            answer = text(f"{message} ({min_val}-{max_val}):").ask()
            if answer:
                num = int(answer)
                return max(min_val, min(max_val, num))
        except:
            pass
        return default

    def analyze_short_term_results(self, results: List):
        """Analyze short-term scan results with custom questions support"""
        answer = self.ask_analysis_type()

        if not answer:
            return

        from screens.ai_analysis import AIAnalysis

        ai = AIAnalysis()

        if "each" in answer:
            count = self._ask_number("How many?", 1, len(results), 3)
            for r in results[:count]:
                self._analyze_short_term_single(ai, r)

        elif "summary" in answer:
            self._analyze_short_term_summary(ai, results)

        elif "Custom question" in answer:
            self._custom_question_short_term(ai, results)

        elif "Custom number" in answer:
            count = self._ask_number("How many?", 1, len(results), 5)
            for r in results[:count]:
                self._analyze_short_term_single(ai, r)

    def _analyze_short_term_single(self, ai, signal):
        """Analyze single short-term signal"""

        class MockStock:
            def __init__(self, s):
                self.ticker = s.ticker
                self.current_price = s.price
                self.sma_20 = s.support
                self.sma_50 = s.support * 0.98
                self.sma_200 = s.support * 0.95
                self.rsi = s.rsi
                self.macd = 0.001
                self.macd_signal = 0.0005
                self.atr_percent = 3.0
                self.volatility_rank = 50
                self.trend_score = s.momentum_score
                self.overall_score = s.overall_score
                self.trend = type("obj", (object,), {"value": s.trend})()

        ai.analyze_stocks([MockStock(signal)])

    def _analyze_short_term_summary(self, ai, results: List):
        """Summary of short-term results"""
        prompt_parts = ["Analyze these short-term trading opportunities:\n"]

        for r in results[:10]:
            prompt_parts.append(f"""
{r.ticker}:
  Price: {r.price:,.0f} | RSI: {r.rsi:.1f} | Vol Ratio: {r.volume_ratio:.1f}x
  Entry: {r.entry_price:,.0f} | Stop Loss: {r.stop_loss:,.0f} | Target: {r.target_price:,.0f}
  Risk/Reward: 1:{r.risk_reward:.1f}
  Signals: {", ".join(r.signals)}
""")

        prompt_parts.append("\nProvide summary analysis in Indonesian (3-5 poin utama)")
        response = ai.client.chat(
            [{"role": "user", "content": "\n".join(prompt_parts)}],
            system_prompt=ai.system_prompt,
        )
        if response:
            self.console.print(
                Panel(response, title="AI Summary", border_style="green")
            )

    def _custom_question_short_term(self, ai, results: List):
        """Custom questions about short-term results"""
        self.console.print("\n[bold cyan]Custom Question Mode[/bold cyan]")
        self.console.print(
            "[dim]Ask anything about the trading signals. Type 'back' to exit.[/dim]"
        )

        context_parts = ["SHORT-TERM TRADING SIGNALS:\n"]
        for r in results[:15]:
            context_parts.append(f"""
{r.ticker}:
  Price: {r.price:,.0f} | RSI: {r.rsi:.1f} | Vol Ratio: {r.volume_ratio:.1f}x
  Momentum: {r.momentum_score:.0f} | Accumulation: {r.accumulation_score:.0f} | Breakout: {r.breakout_score:.0f}
  Entry: {r.entry_price:,.0f} | SL: {r.stop_loss:,.0f} | TP: {r.target_price:,.0f}
  R/R: 1:{r.risk_reward:.1f}
  Signals: {", ".join(r.signals)}
""")

        context = "\n".join(context_parts)

        while True:
            try:
                question = text("Your question:").ask()

                if not question or question.lower() in ["back", "exit", "quit", "done"]:
                    break

                full_prompt = f"""{context}

USER QUESTION: {question}

Answer based on the trading signals above. Be specific about entry/exit points, risk levels, and timing. Answer in Indonesian."""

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
