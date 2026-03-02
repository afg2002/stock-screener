"""
Stock Detail View - Detailed stock information with charts
"""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import print
from rich.prompt import Prompt
from questionary import select
from typing import Optional, List
from datetime import datetime


class StockDetail:
    """Detailed stock information view"""

    def __init__(self):
        self.console = Console()

    def run(self, ticker: Optional[str] = None):
        """Run stock detail view"""
        from data.data_provider import DataProvider

        print("\n" + "=" * 60)
        print("[bold cyan]📊 STOCK DETAIL VIEW[/bold cyan]")
        print("=" * 60)

        if not ticker:
            ticker = Prompt.ask("Enter ticker symbol (e.g., BBCA)", default="BBCA")

        ticker = ticker.upper().replace(".JK", "") + ".JK"

        data_provider = DataProvider()

        print(f"\n[cyan]Loading {ticker}...[/cyan]")

        # Get stock info
        info = data_provider.get_stock_info(ticker)
        if not info:
            print(f"[red]Could not fetch data for {ticker}[/red]")
            return

        # Get historical data for chart
        df = data_provider.get_historical_data(ticker, period="1mo")

        # Display stock info
        self._display_stock_info(info)

        # Display price chart (ASCII)
        if df is not None and not df.empty:
            self._display_price_chart(df, ticker)
            self._display_technical_indicators(df, ticker)

        # Action menu
        self._action_menu(ticker, info, df)

    def _display_stock_info(self, info: dict):
        """Display stock information"""
        ticker = info.get("ticker", "N/A")
        name = info.get("name", "N/A")
        price = info.get("price", 0)
        prev_close = info.get("previous_close", 0)
        change = ((price - prev_close) / prev_close * 100) if prev_close > 0 else 0

        header = Text()
        header.append(f"{ticker} - {name}\n", style="bold cyan")
        header.append(f"Price: ", style="dim")
        header.append(f"{price:,.0f} IDR ", style="bold green")

        if change >= 0:
            header.append(f"(+{change:.2f}%)", style="green")
        else:
            header.append(f"({change:.2f}%)", style="red")

        print(Panel(header, title="[bold]Stock Info[/bold]", border_style="cyan"))

        # Details table
        table = Table(show_header=False, border_style="cyan", pad_edge=False)
        table.add_column("Label", style="dim", width=20)
        table.add_column("Value", justify="right")

        table.add_row("Previous Close", f"{prev_close:,.0f}")
        table.add_row("Open", f"{info.get('open', 0):,.0f}")
        table.add_row("Day High", f"{info.get('day_high', 0):,.0f}")
        table.add_row("Day Low", f"{info.get('day_low', 0):,.0f}")
        table.add_row("Volume", f"{info.get('volume', 0):,.0f}")
        table.add_row("52W High", f"{info.get('52w_high', 0):,.0f}")
        table.add_row("52W Low", f"{info.get('52w_low', 0):,.0f}")

        print(table)

    def _display_price_chart(self, df, ticker: str):
        """Display ASCII price chart"""
        print(f"\n[bold cyan]📈 Price Chart - {ticker} (1 Month)[/bold cyan]")

        if df.empty:
            print("[dim]No data available[/dim]")
            return

        closes = df["Close"].dropna()
        if len(closes) < 2:
            print("[dim]Insufficient data for chart[/dim]")
            return

        # Create ASCII chart
        chart = self._create_ascii_chart(closes.tolist())
        print(chart)

    def _create_ascii_chart(
        self, data: List[float], width: int = 60, height: int = 15
    ) -> str:
        """Create ASCII chart from price data"""
        if not data:
            return "[dim]No data[/dim]"

        min_val = min(data)
        max_val = max(data)
        range_val = max_val - min_val if max_val != min_val else 1

        # Normalize data to chart height
        normalized = [int((v - min_val) / range_val * (height - 1)) for v in data]

        # Sample data to fit width
        if len(normalized) > width:
            step = len(normalized) / width
            sampled = [normalized[int(i * step)] for i in range(width)]
        else:
            sampled = normalized

        # Build chart rows
        chart_lines = []
        for row in range(height - 1, -1, -1):
            line = ""
            for val in sampled:
                if val >= row:
                    line += "█"
                else:
                    line += " "
            price_label = f"{min_val + (range_val * row / (height - 1)):,.0f}"
            chart_lines.append(f"{price_label:>12} │ {line}")

        # Add x-axis
        chart_lines.append(" " * 12 + "└" + "─" * width)

        return "\n".join([f"[cyan]{line}[/cyan]" for line in chart_lines])

    def _display_technical_indicators(self, df, ticker: str):
        """Display technical indicators"""
        from indicators.technical import TechnicalIndicators

        print(f"\n[bold cyan]📊 Technical Indicators[/bold cyan]")

        indicators = TechnicalIndicators()
        analysis = indicators.calculate_all(df, ticker)

        if not analysis:
            print("[dim]Could not calculate indicators[/dim]")
            return

        table = Table(show_header=False, border_style="cyan", pad_edge=False)
        table.add_column("Indicator", style="dim", width=20)
        table.add_column("Value", justify="right")
        table.add_column("Signal", justify="center")

        # SMA
        table.add_row("SMA 20", f"{analysis.sma_20:,.0f}", "─")
        table.add_row("SMA 50", f"{analysis.sma_50:,.0f}", "─")
        table.add_row("SMA 200", f"{analysis.sma_200:,.0f}", "─")

        # RSI
        rsi_signal = (
            "🔴 Overbought"
            if analysis.rsi > 70
            else "🟢 Oversold"
            if analysis.rsi < 30
            else "🟡 Neutral"
        )
        table.add_row("RSI (14)", f"{analysis.rsi:.2f}", rsi_signal)

        # MACD
        macd_signal = "🟢 Bullish" if analysis.macd_histogram > 0 else "🔴 Bearish"
        table.add_row("MACD", f"{analysis.macd:.4f}", macd_signal)
        table.add_row("MACD Signal", f"{analysis.macd_signal:.4f}", "─")
        table.add_row("MACD Hist", f"{analysis.macd_histogram:.4f}", macd_signal)

        # Volatility
        table.add_row("ATR %", f"{analysis.atr_percent:.2f}%", "─")

        # Scores
        trend_color = (
            "green"
            if analysis.trend_score >= 60
            else "yellow"
            if analysis.trend_score >= 40
            else "red"
        )
        table.add_row(
            "Trend Score",
            f"{analysis.trend_score:.1f}/100",
            f"[{trend_color}]{'📈' if analysis.trend_score >= 60 else '📉'}[/{trend_color}]",
        )

        overall_color = (
            "green"
            if analysis.overall_score >= 70
            else "yellow"
            if analysis.overall_score >= 50
            else "red"
        )
        table.add_row(
            "Overall Score",
            f"{analysis.overall_score:.1f}/100",
            f"[{overall_color}]●[/{overall_color}]",
        )

        print(table)

        # Recommendation
        if analysis.overall_score >= 70:
            rec = "[bold green]🟢 STRONG BUY[/bold green]"
        elif analysis.overall_score >= 55:
            rec = "[green]🟢 BUY[/green]"
        elif analysis.overall_score >= 45:
            rec = "[yellow]🟡 HOLD[/yellow]"
        else:
            rec = "[red]🔴 SELL[/red]"

        print(f"\n[bold]Recommendation:[/bold] {rec}")

    def _action_menu(self, ticker: str, info: dict, df):
        """Show action menu"""
        while True:
            choice = select(
                "Actions:",
                choices=[
                    "🤖 AI Analysis",
                    "📊 Compare with Another Stock",
                    "📋 Export to CSV",
                    "🔄 Refresh",
                    "⬅️ Back",
                ],
            ).ask()

            if not choice or "Back" in choice:
                break
            elif "AI" in choice:
                self._ai_analysis(ticker, info, df)
            elif "Compare" in choice:
                self._compare_stocks(ticker, df)
            elif "Export" in choice:
                self._export_data(ticker, info, df)
            elif "Refresh" in choice:
                self.run(ticker.replace(".JK", ""))
                break

    def _ai_analysis(self, ticker: str, info: dict, df):
        """Get AI analysis for stock"""
        from screens.ai_analysis import AIAnalysis

        ai = AIAnalysis()
        if not ai.check_api_key():
            return

        # Create a mock analysis object
        class MockAnalysis:
            pass

        analysis = MockAnalysis()
        analysis.ticker = ticker.replace(".JK", "")
        analysis.current_price = info.get("price", 0)
        analysis.sma_20 = 0
        analysis.sma_50 = 0
        analysis.sma_200 = 0
        analysis.rsi = 50
        analysis.macd = 0
        analysis.macd_signal = 0
        analysis.macd_histogram = 0
        analysis.atr_percent = 0
        analysis.volatility_rank = 50
        analysis.trend_score = 50
        analysis.overall_score = 50
        analysis.trend = type("Trend", (), {"value": "sideways"})()

        # Calculate real indicators if df available
        if df is not None and not df.empty:
            from indicators.technical import TechnicalIndicators

            real_analysis = TechnicalIndicators().calculate_all(df, ticker)
            if real_analysis:
                analysis = real_analysis

        print(f"\n[cyan]Analyzing {ticker} with AI...[/cyan]")
        result = ai._generate_analysis(analysis)
        ai._display_analysis(result, ticker.replace(".JK", ""))

    def _compare_stocks(self, ticker1: str, df1):
        """Compare with another stock"""
        ticker2 = Prompt.ask("Enter ticker to compare", default="BBRI")
        ticker2 = ticker2.upper().replace(".JK", "") + ".JK"

        from data.data_provider import DataProvider
        from indicators.technical import TechnicalIndicators

        dp = DataProvider()
        info2 = dp.get_stock_info(ticker2)
        df2 = dp.get_historical_data(ticker2, period="1mo")

        if not info2:
            print(f"[red]Could not fetch {ticker2}[/red]")
            return

        print(f"\n[bold cyan]📊 Comparing {ticker1} vs {ticker2}[/bold cyan]\n")

        table = Table(border_style="cyan")
        table.add_column("Metric", style="dim")
        table.add_column(ticker1.replace(".JK", ""), justify="right")
        table.add_column(ticker2.replace(".JK", ""), justify="right")

        # Price comparison
        info1 = dp.get_stock_info(ticker1) or {}
        table.add_row(
            "Price", f"{info1.get('price', 0):,.0f}", f"{info2.get('price', 0):,.0f}"
        )
        table.add_row(
            "Day High",
            f"{info1.get('day_high', 0):,.0f}",
            f"{info2.get('day_high', 0):,.0f}",
        )
        table.add_row(
            "Day Low",
            f"{info1.get('day_low', 0):,.0f}",
            f"{info2.get('day_low', 0):,.0f}",
        )
        table.add_row(
            "Volume", f"{info1.get('volume', 0):,.0f}", f"{info2.get('volume', 0):,.0f}"
        )
        table.add_row(
            "52W High",
            f"{info1.get('52w_high', 0):,.0f}",
            f"{info2.get('52w_high', 0):,.0f}",
        )
        table.add_row(
            "52W Low",
            f"{info1.get('52w_low', 0):,.0f}",
            f"{info2.get('52w_low', 0):,.0f}",
        )

        print(table)

    def _export_data(self, ticker: str, info: dict, df):
        """Export stock data"""
        from utils.helpers import export_to_json, export_to_csv

        choice = select("Export format:", choices=["CSV", "JSON", "Cancel"]).ask()

        if choice == "Cancel":
            return

        data = {
            "ticker": ticker,
            "info": info,
            "exported_at": datetime.now().isoformat(),
        }

        filename = f"{ticker.replace('.JK', '')}_{datetime.now().strftime('%Y%m%d')}"

        if choice == "CSV":
            export_to_csv([info], f"{filename}.csv")
        else:
            export_to_json(data, f"{filename}.json")


class QuickQuote:
    """Quick stock quote lookup"""

    def run(self):
        """Run quick quote"""
        from data.data_provider import DataProvider

        print("\n" + "=" * 60)
        print("[bold cyan]💱 QUICK QUOTE[/bold cyan]")
        print("=" * 60)

        while True:
            ticker = Prompt.ask("\nEnter ticker (or 'back' to exit)", default="BBCA")

            if ticker.lower() == "back":
                break

            ticker = ticker.upper().replace(".JK", "") + ".JK"

            dp = DataProvider()
            info = dp.get_stock_info(ticker)

            if not info:
                print(f"[red]Could not fetch {ticker}[/red]")
                continue

            # Display quick info
            self._display_quick_info(info)

    def _display_quick_info(self, info: dict):
        """Display quick stock info"""
        ticker = info.get("ticker", "N/A")
        price = info.get("price", 0)
        prev_close = info.get("previous_close", 0)
        change = ((price - prev_close) / prev_close * 100) if prev_close > 0 else 0

        change_str = f"+{change:.2f}%" if change >= 0 else f"{change:.2f}%"
        change_color = "green" if change >= 0 else "red"

        print(f"\n[bold]{ticker}[/bold] - {info.get('name', 'N/A')}")
        print(f"  Price: [bold]{price:,.0f}[/bold] IDR")
        print(f"  Change: [{change_color}]{change_str}[/{change_color}]")
        print(
            f"  High: {info.get('day_high', 0):,.0f} | Low: {info.get('day_low', 0):,.0f}"
        )
        print(f"  Volume: {info.get('volume', 0):,.0f}")
