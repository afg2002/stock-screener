"""
BSJP Scanner - Beli Sore Jual Pagi (Buy Afternoon Sell Morning)
Based on github.com/Prantoe/screening-bsjp logic

Strategy: Buy in afternoon (15:30-15:40 WIB), sell next morning opening
Uses intraday 1m data from Yahoo Finance
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import requests
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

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


@dataclass
class BSJPResult:
    """BSJP screening result"""

    ticker: str
    price: float
    change_pct: float
    volume: int
    volume_avg: int
    volume_ratio: float
    value: float
    value_avg: float
    rsi: float
    price_range_low: float
    price_range_high: float
    flow_hint: str  # AKUM, DISTRIB, MOMO
    mode: str  # SAFE, NORMAL, AGGRESSIVE
    entry_timing: str
    reason: str
    score: float


class BSJPScanner:
    """BSJP Scanner with intraday 1m data analysis"""

    # Mode configurations (from Prantoe repo)
    MODES = {
        "SAFE": {
            "min_price": 200,
            "max_price": 2000,
            "min_volume": 5_000_000,  # 5M
            "min_value": 1_000_000_000,  # 1B
            "min_change": 0.5,
            "max_change": 10,
        },
        "NORMAL": {
            "min_price": 50,
            "max_price": 2000,
            "min_volume": 3_000_000,  # 3M
            "min_value": 300_000_000,  # 300M
            "min_change": 0.5,
            "max_change": 15,
        },
        "AGGRESSIVE": {
            "min_price": 50,
            "max_price": 3000,
            "min_volume": 1_000_000,  # 1M
            "min_value": 100_000_000,  # 100M
            "min_change": 0.1,
            "max_change": 25,
        },
    }

    def __init__(self):
        self.console = Console()
        self.base_url = "https://query1.finance.yahoo.com/v8/finance/chart"

    def _fetch_intraday_data(self, ticker: str) -> Optional[pd.DataFrame]:
        """Fetch intraday 1m data from Yahoo Finance"""
        try:
            url = f"{self.base_url}/{ticker}?interval=1m&range=1d"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            response = requests.get(url, headers=headers, timeout=10)

            if response.status_code != 200:
                return None

            data = response.json()
            result = data.get("chart", {}).get("result", [])

            if not result:
                return None

            result = result[0]
            timestamps = result.get("timestamp", [])
            indicators = result.get("indicators", {})
            quote = indicators.get("quote", [{}])[0] if indicators.get("quote") else {}

            if not timestamps:
                return None

            df_data = {
                "Open": quote.get("open", []),
                "High": quote.get("high", []),
                "Low": quote.get("low", []),
                "Close": quote.get("close", []),
                "Volume": quote.get("volume", []),
            }

            df = pd.DataFrame(df_data)
            df.index = pd.to_datetime(timestamps, unit="s")

            # Filter to Indonesia market hours (09:30-16:00 WITA/WIB equivalent)
            # Yahoo uses UTC, Indonesia is UTC+7
            # Market hours: 09:30-16:00 WIB = 02:30-09:00 UTC
            df = df[df.index.hour >= 2]
            df = df[df.index.hour <= 9]

            return df

        except Exception as e:
            return None

    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> float:
        """Calculate RSI from intraday data"""
        if len(prices) < period + 1:
            return 50.0

        delta = prices.diff()
        gain = delta.where(delta > 0, 0).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        return float(rsi.iloc[-1]) if not rsi.empty else 50.0

    def _detect_flow_hint(self, df: pd.DataFrame) -> str:
        """Detect flow hint: AKUM (Accumulation), DISTRIB (Distribution), MOMO (Momentum)"""
        if df is None or len(df) < 30:
            return "MOMO"

        closes = df["Close"].dropna()
        volumes = df["Volume"].dropna()

        if len(closes) < 30:
            return "MOMO"

        # Calculate price change in last 30 minutes
        recent_closes = closes[-30:]
        early_closes = closes[:30]

        price_change = (
            (recent_closes.mean() - early_closes.mean()) / early_closes.mean() * 100
        )

        # Calculate volume trend
        recent_vol = volumes[-30:].mean()
        early_vol = volumes[:30].mean()

        vol_ratio = recent_vol / early_vol if early_vol > 0 else 1

        # Detect flow based on price and volume
        if price_change > 1 and vol_ratio > 1.2:
            return "AKUM"  # Accumulation - buying pressure
        elif price_change < -1 and vol_ratio > 1.2:
            return "DISTRIB"  # Distribution - selling pressure
        else:
            return "MOMO"  # Momentum - neutral

    def _analyze_stock(self, ticker: str, mode: str) -> Optional[BSJPResult]:
        """Analyze a single stock for BSJP opportunity"""
        config = self.MODES[mode]

        # Fetch intraday data
        df = self._fetch_intraday_data(ticker)

        if df is None or df.empty:
            # Fallback to regular data
            return self._analyze_stock_fallback(ticker, mode)

        # Get latest data
        closes = df["Close"].dropna()
        volumes = df["Volume"].dropna()

        if closes.empty:
            return None

        current_price = float(closes.iloc[-1])

        # Price filter
        if not (config["min_price"] <= current_price <= config["max_price"]):
            return None

        # Calculate volume metrics
        current_volume = int(volumes.iloc[-1]) if len(volumes) > 0 else 0
        volume_avg = int(volumes.mean()) if len(volumes) > 0 else 0
        volume_ratio = current_volume / volume_avg if volume_avg > 0 else 1

        # Volume filter
        if current_volume < config["min_volume"]:
            return None

        # Calculate value (price * volume)
        current_value = current_price * current_volume
        value_avg = current_price * volume_avg

        # Value filter
        if current_value < config["min_value"]:
            return None

        # Calculate change from open
        open_price = float(df["Open"].iloc[0]) if len(df) > 0 else current_price
        change_pct = ((current_price - open_price) / open_price) * 100

        # Change filter
        if not (config["min_change"] <= abs(change_pct) <= config["max_change"]):
            return None

        # Calculate RSI
        rsi = self._calculate_rsi(closes)

        # Calculate price range (intraday)
        price_high = float(df["High"].max())
        price_low = float(df["Low"].min())

        # Detect flow hint
        flow_hint = self._detect_flow_hint(df)

        # Entry timing
        entry_timing = "15:30-15:40 WIB"

        # Generate reason
        reason_parts = []
        if flow_hint == "AKUM":
            reason_parts.append("Accumulation detected")
        elif flow_hint == "DISTRIB":
            reason_parts.append("Distribution detected")
        else:
            reason_parts.append("Momentum play")

        if volume_ratio > 2:
            reason_parts.append(f"High vol ({volume_ratio:.1f}x)")

        if rsi < 40:
            reason_parts.append("Oversold")
        elif rsi > 60:
            reason_parts.append("Overbought")

        # Calculate score
        score = 50
        if flow_hint == "AKUM":
            score += 20
        elif flow_hint == "MOMO":
            score += 10

        if volume_ratio > 1.5:
            score += 15

        if 30 < rsi < 50:  # Slightly oversold
            score += 10

        if change_pct > 0:
            score += 5

        score = min(score, 100)

        return BSJPResult(
            ticker=ticker,
            price=current_price,
            change_pct=change_pct,
            volume=current_volume,
            volume_avg=volume_avg,
            volume_ratio=volume_ratio,
            value=current_value,
            value_avg=value_avg,
            rsi=rsi,
            price_range_low=price_low,
            price_range_high=price_high,
            flow_hint=flow_hint,
            mode=mode,
            entry_timing=entry_timing,
            reason=", ".join(reason_parts),
            score=score,
        )

    def _analyze_stock_fallback(self, ticker: str, mode: str) -> Optional[BSJPResult]:
        """Fallback analysis using regular data when intraday fails"""
        config = self.MODES[mode]

        try:
            url = f"{self.base_url}/{ticker}?interval=5m&range=1d"
            headers = {"User-Agent": "Mozilla/5.0"}
            response = requests.get(url, headers=headers, timeout=10)

            if response.status_code != 200:
                return None

            data = response.json()
            result = data.get("chart", {}).get("result", [])

            if not result:
                return None

            result = result[0]
            meta = result.get("meta", {})

            current_price = meta.get("regularMarketPrice", 0)
            if not current_price:
                return None

            # Price filter
            if not (config["min_price"] <= current_price <= config["max_price"]):
                return None

            previous_close = meta.get("previousClose", current_price)
            change_pct = ((current_price - previous_close) / previous_close) * 100

            # Change filter
            if not (config["min_change"] <= abs(change_pct) <= config["max_change"]):
                return None

            volume = meta.get("regularMarketVolume", 0)
            avg_volume = (
                meta.get("averageDailyVolume3Month", 0) / 78
            )  # Approximate daily

            if volume < config["min_volume"]:
                return None

            value = current_price * volume

            if value < config["min_value"]:
                return None

            volume_ratio = volume / avg_volume if avg_volume > 0 else 1

            # Get some intraday data for RSI approximation
            indicators = result.get("indicators", {})
            quote = indicators.get("quote", [{}])[0] if indicators.get("quote") else {}
            closes = [c for c in quote.get("close", []) if c is not None]

            if len(closes) >= 14:
                rsi = self._calculate_rsi(pd.Series(closes))
            else:
                rsi = 50

            flow_hint = "MOMO"
            if change_pct > 1 and volume_ratio > 1.5:
                flow_hint = "AKUM"
            elif change_pct < -1 and volume_ratio > 1.5:
                flow_hint = "DISTRIB"

            score = 50
            if flow_hint == "AKUM":
                score += 20
            if volume_ratio > 1.5:
                score += 15
            if 30 < rsi < 50:
                score += 10
            score = min(score, 100)

            return BSJPResult(
                ticker=ticker,
                price=current_price,
                change_pct=change_pct,
                volume=volume,
                volume_avg=int(avg_volume),
                volume_ratio=volume_ratio,
                value=value,
                value_avg=value,
                rsi=rsi,
                price_range_low=current_price * 0.98,
                price_range_high=current_price * 1.02,
                flow_hint=flow_hint,
                mode=mode,
                entry_timing="15:30-15:40 WIB",
                reason=f"{flow_hint}, Vol {volume_ratio:.1f}x",
                score=score,
            )

        except Exception:
            return None

    def scan(
        self, tickers: List[str], mode: str = "NORMAL", max_workers: int = 20
    ) -> List[BSJPResult]:
        """Scan tickers for BSJP opportunities"""
        results = []

        def scan_ticker(ticker: str) -> Optional[BSJPResult]:
            return self._analyze_stock(ticker, mode)

        total = len(tickers)

        with Progress(
            SpinnerColumn(style="cyan"),
            TextColumn("[bold cyan]{task.description}[/bold cyan]"),
            BarColumn(bar_width=40, complete_style="cyan", finished_style="green"),
            TaskProgressColumn(),
            console=self.console,
        ) as progress:
            task = progress.add_task(f"Scanning {mode} mode...", total=total)

            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = {executor.submit(scan_ticker, t): t for t in tickers}

                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        results.append(result)
                    progress.update(task, advance=1)

        # Sort by score
        results.sort(key=lambda x: x.score, reverse=True)
        return results

    def display_results(self, results: List[BSJPResult], mode: str):
        """Display BSJP scan results"""
        if not results:
            self.console.print("[bold yellow]No BSJP candidates found[/bold yellow]")
            return

        self.console.print(
            f"\n[bold green]Found {len(results)} BSJP candidates ({mode} mode)[/bold green]\n"
        )

        table = Table(
            title=f"[bold cyan]BSJP Scanner - {mode} Mode[/bold cyan]",
            show_header=True,
            header_style="bold cyan",
            border_style="cyan",
            expand=True,
        )

        table.add_column("No.", style="dim", width=4)
        table.add_column("Ticker", style="bold yellow", width=8)
        table.add_column("Price", justify="right", width=10)
        table.add_column("Change", justify="right", width=8)
        table.add_column("Volume", justify="right", width=12)
        table.add_column("Vol.Ratio", justify="right", width=9)
        table.add_column("Flow", width=8)
        table.add_column("RSI", justify="center", width=5)
        table.add_column("Score", justify="center", width=6)
        table.add_column("Reason", width=25)

        for i, r in enumerate(results[:25], 1):
            flow_color = (
                "green"
                if r.flow_hint == "AKUM"
                else "red"
                if r.flow_hint == "DISTRIB"
                else "yellow"
            )
            score_color = (
                "green" if r.score >= 70 else "cyan" if r.score >= 60 else "yellow"
            )

            table.add_row(
                str(i),
                r.ticker.replace(".JK", ""),
                f"{r.price:,.0f}",
                f"[green]{r.change_pct:+.2f}%[/green]"
                if r.change_pct >= 0
                else f"[red]{r.change_pct:+.2f}%[/red]",
                f"{r.volume / 1e6:.1f}M",
                f"[cyan]{r.volume_ratio:.1f}x[/cyan]"
                if r.volume_ratio > 1.5
                else f"{r.volume_ratio:.1f}x",
                f"[{flow_color}]{r.flow_hint}[/{flow_color}]",
                f"{r.rsi:.0f}",
                f"[bold {score_color}]{r.score:.0f}[/bold {score_color}]",
                r.reason[:25],
            )

        self.console.print(table)

        # Show entry recommendation
        self._show_entry_recommendation(results[:3], mode)

    def _show_entry_recommendation(self, results: List[BSJPResult], mode: str):
        """Show entry recommendations for top picks"""
        if not results:
            return

        self.console.print("\n[bold cyan]TOP PICKS - Entry Recommendation[/bold cyan]")
        self.console.print("-" * 60)

        for i, r in enumerate(results, 1):
            self.console.print(
                f"\n[bold]{i}. {r.ticker.replace('.JK', '')}[/bold] ({r.mode} Mode)"
            )
            self.console.print(
                f"   Price: {r.price:,.0f} | Change: {r.change_pct:+.2f}%"
            )
            self.console.print(
                f"   Volume: {r.volume / 1e6:.1f}M ({r.volume_ratio:.1f}x avg)"
            )
            self.console.print(f"   Flow: {r.flow_hint} | RSI: {r.rsi:.0f}")
            self.console.print(
                f"   [green]Entry: {r.entry_timing}[/green] (wait for price dip)"
            )
            self.console.print(
                f"   [red]Stop Loss: {r.price_range_low:,.0f} (-{((r.price - r.price_range_low) / r.price) * 100:.1f}%)[/red]"
            )
            self.console.print(
                f"   [cyan]Target (Tomorrow Open): {r.price * 1.02:,.0f} (+2%)[/cyan]"
            )
            self.console.print(f"   Reason: {r.reason}")

    def run(self):
        """Run BSJP Scanner"""
        from data.data_provider import DataProvider

        self.console.print("\n" + "=" * 60)
        self.console.print("[bold cyan]BSJP SCREENER - Beli Sore Jual Pagi[/bold cyan]")
        self.console.print("=" * 60)
        self.console.print("[dim]Strategy: Buy 15:30-15:40, Sell next day open[/dim]\n")

        # Select mode
        from questionary import select

        mode = select(
            message="Select BSJP mode:",
            choices=[
                "SAFE - Conservative (Price 200-2000, Vol 5M+)",
                "NORMAL - Balanced (Price 50-2000, Vol 3M+)",
                "AGGRESSIVE - High Risk (Price 50-3000, Vol 1M+)",
            ],
        ).ask()

        if not mode:
            return

        if "SAFE" in mode:
            mode_name = "SAFE"
        elif "NORMAL" in mode:
            mode_name = "NORMAL"
        else:
            mode_name = "AGGRESSIVE"

        # Select scan range
        scan_all = select(
            message="Scan range:",
            choices=[
                "Top 50 stocks (faster)",
                "All 900+ stocks (comprehensive)",
            ],
        ).ask()

        scan_all = "All" in scan_all if scan_all else False

        # Get tickers
        if scan_all:
            tickers = DataProvider.get_all_indonesian_tickers()
        else:
            tickers = DataProvider.DEFAULT_TICKERS[:50]

        self.console.print(
            f"\n[bold cyan]Scanning {len(tickers)} stocks in {mode_name} mode...[/bold cyan]\n"
        )

        results = self.scan(tickers, mode=mode_name)

        self.display_results(results, mode_name)

        if results:
            self._ask_ai_analysis(results[:5])

    def _ask_ai_analysis(self, results: List[BSJPResult]):
        """Ask for AI analysis"""
        from questionary import select

        try:
            answer = select(
                message="AI Analysis:",
                choices=[
                    "Analyze top picks",
                    "No thanks",
                ],
            ).ask()

            if "Analyze" in answer:
                self._run_ai_analysis(results)

        except Exception:
            pass

    def _run_ai_analysis(self, results: List[BSJPResult]):
        """Run AI analysis on BSJP results"""
        from screens.ai_analysis import AIAnalysis

        ai = AIAnalysis()

        prompt = f"""Analyze these BSJP (Beli Sore Jual Pagi) stock candidates for day trading:

"""

        for r in results:
            prompt += f"""
{r.ticker}:
  Price: {r.price:,.0f} | Change: {r.change_pct:+.2f}%
  Volume: {r.volume / 1e6:.1f}M ({r.volume_ratio:.1f}x avg)
  Flow: {r.flow_hint} | RSI: {r.rsi:.0f}
  Entry: {r.entry_timing} | Mode: {r.mode}
  Reason: {r.reason}
"""

        prompt += """
Provide:
1. Top 3 picks with reasoning
2. Risk assessment
3. Entry timing recommendation
4. Expected outcome

Answer in Indonesian."""

        self.console.print("\n[dim]Generating AI analysis...[/dim]")
        response = ai.client.chat(
            [{"role": "user", "content": prompt}],
            system_prompt="You are a stock trading expert specializing in Indonesian stocks and day trading strategies.",
        )

        if response:
            self.console.print(
                Panel(response, title="AI Analysis", border_style="green")
            )


def run_bsjp():
    """Entry point for BSJP scanner"""
    scanner = BSJPScanner()
    scanner.run()
