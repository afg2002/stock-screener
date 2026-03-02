"""
Short-Term Trading Scanner - 1-7 Days Strategy
Detect: Momentum, Accumulation, Volume Surge, Breakout Signals
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich import print
from questionary import select
from concurrent.futures import ThreadPoolExecutor, as_completed


@dataclass
class ShortTermSignal:
    ticker: str
    price: float
    change_pct: float
    volume: float
    volume_ratio: float
    rsi: float
    macd_signal: str
    trend: str
    support: float
    resistance: float
    distance_to_resistance: float
    accumulation_score: float
    momentum_score: float
    breakout_score: float
    overall_score: float
    signals: List[str]
    entry_price: float
    stop_loss: float
    target_price: float
    risk_reward: float
    # New fields
    gap_pct: float = 0.0
    gap_type: str = "none"
    foreign_flow: str = "neutral"
    sector: str = ""


class ShortTermScanner:
    """Scanner for 1-7 days trading strategy"""

    def __init__(self):
        self.console = Console()

    def run(self):
        self.console.print("\n" + "=" * 60)
        self.console.print(
            "[bold cyan]SHORT-TERM TRADING SCANNER (1-7 Days)[/bold cyan]"
        )
        self.console.print(
            "[dim]Deteksi: Momentum, Akumulasi, Volume Surge, Breakout[/dim]"
        )
        self.console.print("=" * 60)

        scan_type = self._select_scan_type()

        if scan_type == "momentum":
            self._scan_momentum()
        elif scan_type == "accumulation":
            self._scan_accumulation()
        elif scan_type == "breakout":
            self._scan_breakout()
        elif scan_type == "all":
            self._scan_all()

    def _select_scan_type(self) -> str:
        choices = [
            "All-in-One Scanner (Recommended)",
            "Momentum Scanner - Saham trending naik",
            "Accumulation Scanner - Deteksi akumulasi bandar",
            "Breakout Scanner - Mendekati resistance",
            "Back to Main Menu",
        ]

        answer = select("Pilih scanner:", choices=choices).ask()

        if "All-in-One" in answer:
            return "all"
        elif "Momentum" in answer:
            return "momentum"
        elif "Accumulation" in answer:
            return "accumulation"
        elif "Breakout" in answer:
            return "breakout"
        else:
            return "back"

    def _get_all_tickers(self) -> List[str]:
        from data.data_provider import DataProvider

        return DataProvider.get_all_indonesian_tickers()

    def _analyze_single(self, ticker: str) -> Optional[ShortTermSignal]:
        """Analyze single stock for short-term signals"""
        from data.data_provider import DataProvider

        try:
            dp = DataProvider()
            df = dp.get_historical_data(ticker, period="2mo")

            if df is None or len(df) < 30:
                return None

            close = df["Close"].dropna()
            high = df["High"].dropna() if "High" in df.columns else close
            low = df["Low"].dropna() if "Low" in df.columns else close
            volume = df["Volume"].dropna() if "Volume" in df.columns else pd.Series([0])

            if close.empty or len(close) < 20:
                return None

            current_price = float(close.iloc[-1])
            prev_close = float(close.iloc[-2]) if len(close) > 1 else current_price
            change_pct = (
                ((current_price - prev_close) / prev_close * 100)
                if prev_close > 0
                else 0
            )

            # Gap Analysis
            open_price = (
                float(df["Open"].iloc[-1]) if "Open" in df.columns else current_price
            )
            gap_pct = (
                ((open_price - prev_close) / prev_close * 100) if prev_close > 0 else 0
            )
            if gap_pct > 1:
                gap_type = "gap_up"
            elif gap_pct < -1:
                gap_type = "gap_down"
            else:
                gap_type = "none"

            sma_5 = float(close.rolling(window=5).mean().iloc[-1])
            sma_10 = float(close.rolling(window=10).mean().iloc[-1])
            sma_20 = float(close.rolling(window=20).mean().iloc[-1])

            delta = close.diff()
            gain = delta.where(delta > 0, 0).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss.replace(0, 0.001)
            rsi = float((100 - (100 / (1 + rs))).iloc[-1])

            ema_12 = close.ewm(span=12, adjust=False).mean()
            ema_26 = close.ewm(span=26, adjust=False).mean()
            macd = ema_12 - ema_26
            macd_signal = macd.ewm(span=9, adjust=False).mean()
            macd_val = float(macd.iloc[-1])
            macd_sig = float(macd_signal.iloc[-1])
            macd_hist = macd_val - macd_sig

            current_vol = float(volume.iloc[-1])
            avg_vol = float(volume.rolling(window=20).mean().iloc[-1])
            volume_ratio = current_vol / avg_vol if avg_vol > 0 else 0

            recent_high = float(high.rolling(window=20).max().iloc[-1])
            recent_low = float(low.rolling(window=20).min().iloc[-1])

            support = sma_20
            resistance = recent_high
            distance_to_resistance = (
                ((resistance - current_price) / current_price * 100)
                if current_price > 0
                else 0
            )

            momentum_score = self._calc_momentum_score(
                current_price,
                sma_5,
                sma_10,
                sma_20,
                rsi,
                macd_hist,
                change_pct,
                gap_pct,
            )
            accumulation_score = self._calc_accumulation_score(
                volume_ratio, change_pct, rsi, current_price, sma_20
            )
            breakout_score = self._calc_breakout_score(
                current_price, resistance, sma_20, distance_to_resistance, volume_ratio
            )

            overall_score = (
                momentum_score * 0.35
                + accumulation_score * 0.35
                + breakout_score * 0.30
            )

            signals = []
            if momentum_score >= 70:
                signals.append("MOMENTUM")
            if accumulation_score >= 70:
                signals.append("AKUMULASI")
            if breakout_score >= 60:
                signals.append("BREAKOUT")
            if volume_ratio > 2:
                signals.append("VOLUME SURGE")
            if 40 <= rsi <= 60:
                signals.append("RSI SEHAT")
            if macd_hist > 0:
                signals.append("MACD+")
            # Gap signals
            if gap_type == "gap_up":
                signals.append("GAP UP")
            elif gap_type == "gap_down":
                signals.append("GAP DOWN")

            trend = (
                "uptrend"
                if current_price > sma_20 > sma_10
                else "downtrend"
                if current_price < sma_20 < sma_10
                else "sideways"
            )

            atr = float(
                (high.rolling(window=14).max() - low.rolling(window=14).min()).mean()
            )

            # Smart Entry/SL/TP calculation
            entry_price = current_price

            # Stop Loss: Use ATR-based with support level
            if atr > 0:
                # ATR stop: 1.5x ATR for tight stop
                atr_stop = current_price - (atr * 1.5)
                # Support stop: Use nearest support
                support_stop = support * 0.98  # 2% below support
                # Use whichever is higher (tighter stop)
                stop_loss = max(atr_stop, support_stop)
            else:
                stop_loss = support * 0.97

            # Target: Use 2:1 risk reward minimum
            if atr > 0:
                # ATR target: 3x ATR for good risk/reward
                atr_target = current_price + (atr * 3)
                # Resistance target
                res_target = resistance
                # Use whichever is lower (more conservative)
                target_price = min(atr_target, res_target)
            else:
                target_price = resistance

            # Risk/Reward ratio
            risk = entry_price - stop_loss
            reward = target_price - entry_price
            risk_reward = (reward / risk) if risk > 0 else 0

            return ShortTermSignal(
                ticker=ticker,
                price=current_price,
                change_pct=change_pct,
                volume=current_vol,
                volume_ratio=volume_ratio,
                rsi=rsi,
                macd_signal="BULLISH" if macd_hist > 0 else "BEARISH",
                trend=trend,
                support=support,
                resistance=resistance,
                distance_to_resistance=distance_to_resistance,
                accumulation_score=accumulation_score,
                momentum_score=momentum_score,
                breakout_score=breakout_score,
                overall_score=overall_score,
                signals=signals,
                entry_price=entry_price,
                stop_loss=stop_loss,
                target_price=target_price,
                risk_reward=risk_reward,
                gap_pct=gap_pct,
                gap_type=gap_type,
                foreign_flow="neutral",
                sector="",
            )
        except Exception:
            return None

    def _calc_momentum_score(
        self, price, sma5, sma10, sma20, rsi, macd_hist, change_pct, gap_pct=0
    ) -> float:
        """Calculate momentum score (0-100) - Improved accuracy"""
        score = 50

        # Price position vs SMAs (0-25 points)
        if price > sma5:
            score += 8
        if price > sma10:
            score += 7
        if price > sma20:
            score += 10

        # SMA alignment (0-15 points)
        if sma5 > sma10 > sma20:
            score += 15
        elif sma5 > sma10:
            score += 8
        elif price > sma20:
            score += 5

        # RSI position (0-15 points)
        if 45 <= rsi <= 65:
            score += 15  # Sweet spot for momentum
        elif 40 <= rsi < 45:
            score += 10
        elif 65 < rsi <= 75:
            score += 8
        elif rsi < 30:
            score -= 5
        elif rsi > 80:
            score -= 10

        # MACD momentum (0-10 points)
        if macd_hist > 0:
            score += 10
        elif macd_hist > -0.5:
            score += 3

        # Daily change momentum (0-10 points)
        if change_pct > 5:
            score += 10
        elif change_pct > 2:
            score += 7
        elif change_pct > 0:
            score += 4

        # Gap Analysis scoring (0-15 points)
        if gap_pct > 3:
            score += 15  # Strong gap up - very bullish
        elif gap_pct > 2:
            score += 12
        elif gap_pct > 1:
            score += 8
        elif gap_pct < -3:
            score -= 15  # Strong gap down - bearish
        elif gap_pct < -2:
            score -= 10
        elif gap_pct < -1:
            score -= 5
        elif change_pct > -2:
            score -= 3

        return min(max(score, 0), 100)

    def _calc_accumulation_score(
        self, volume_ratio, change_pct, rsi, price, sma20
    ) -> float:
        """Calculate accumulation score (0-100) - Improved for Bandar detection"""
        score = 50

        # Volume surge analysis (0-25 points)
        if volume_ratio > 3:
            score += 25  # Strong accumulation signal
        elif volume_ratio > 2:
            score += 18
        elif volume_ratio > 1.5:
            score += 12
        elif volume_ratio > 1.2:
            score += 6

        # Price action with volume (0-20 points)
        # Green candle with high volume = accumulation
        if volume_ratio > 1.5 and change_pct >= 0:
            score += 20
        # Red candle with high volume but small drop = possible accumulation (bandar collecting)
        elif volume_ratio > 2 and change_pct < 0 and abs(change_pct) < 3:
            score += 15
        elif volume_ratio > 1.5 and change_pct < 0 and abs(change_pct) < 2:
            score += 10

        # RSI analysis for accumulation (0-15 points)
        if 40 <= rsi <= 55:
            score += 15  # Building position zone
        elif 35 <= rsi < 40 or 55 < rsi <= 60:
            score += 10
        elif rsi < 30:
            score += 5

        # Price above/below SMA20 (0-10 points)
        if price > sma20:
            score += 10
        elif price > sma20 * 0.95:
            score += 5

        return min(max(score, 0), 100)

    def _calc_breakout_score(
        self, price, resistance, sma20, distance_pct, volume_ratio
    ) -> float:
        """Calculate breakout potential score (0-100) - Improved accuracy"""
        score = 50

        # Distance to resistance (0-25 points)
        if distance_pct <= 1:
            score += 25  # Ready to breakout
        elif distance_pct <= 3:
            score += 20
        elif distance_pct <= 5:
            score += 15
        elif distance_pct <= 8:
            score += 10
        elif distance_pct <= 10:
            score += 5
        elif distance_pct > 15:
            score -= 10  # Too far from resistance

        # Volume confirmation (0-20 points)
        if volume_ratio > 2.5:
            score += 20
        elif volume_ratio > 2:
            score += 15
        elif volume_ratio > 1.5:
            score += 10
        elif volume_ratio > 1.2:
            score += 5

        # Price position vs SMA20 (0-10 points)
        if price > sma20:
            score += 10
        elif price > sma20 * 0.98:
            score += 5

        # Already at resistance = potential breakout (0-5 points)
        if distance_pct <= 0.5:
            score += 5

        return min(max(score, 0), 100)

    def _scan_all(self):
        self.console.print("\n[dim]Mode: All-in-One Scanner[/dim]")

        scan_range = select(
            "Scan range:",
            choices=[
                "Quick (100 stocks, ~30 sec)",
                "Full (all 900+ stocks, ~3 min)",
            ],
        ).ask()

        max_stocks = 100 if "Quick" in scan_range else None

        tickers = self._get_all_tickers()
        if max_stocks:
            tickers = tickers[:max_stocks]

        results = self._run_parallel_scan(tickers)

        if not results:
            self.console.print("[yellow]No signals found[/yellow]")
            return

        results.sort(key=lambda x: x.overall_score, reverse=True)

        self._display_results(results, "ALL-IN-ONE SIGNALS")

        self._ask_ai_analysis(results[:5])

    def _scan_momentum(self):
        self.console.print("\n[dim]Mode: Momentum Scanner[/dim]")

        tickers = self._get_all_tickers()[:100]
        results = self._run_parallel_scan(tickers)

        momentum_results = [r for r in results if r.momentum_score >= 60]
        momentum_results.sort(key=lambda x: x.momentum_score, reverse=True)

        self._display_results(momentum_results, "MOMENTUM SIGNALS")

    def _scan_accumulation(self):
        self.console.print("\n[dim]Mode: Accumulation Scanner[/dim]")

        tickers = self._get_all_tickers()[:100]
        results = self._run_parallel_scan(tickers)

        accum_results = [r for r in results if r.accumulation_score >= 60]
        accum_results.sort(key=lambda x: x.accumulation_score, reverse=True)

        self._display_results(accum_results, "ACCUMULATION SIGNALS")

    def _scan_breakout(self):
        self.console.print("\n[dim]Mode: Breakout Scanner[/dim]")

        tickers = self._get_all_tickers()[:100]
        results = self._run_parallel_scan(tickers)

        breakout_results = [r for r in results if r.breakout_score >= 60]
        breakout_results.sort(key=lambda x: x.breakout_score, reverse=True)

        self._display_results(breakout_results, "BREAKOUT SIGNALS")

    def _run_parallel_scan(self, tickers: List[str]) -> List[ShortTermSignal]:
        """Run parallel scan"""
        results = []
        total = len(tickers)

        with Progress(
            SpinnerColumn(style="cyan"),
            TextColumn("[bold cyan]{task.description}[/bold cyan]"),
            BarColumn(bar_width=40),
            console=self.console,
        ) as progress:
            task = progress.add_task("Scanning stocks...", total=total)

            with ThreadPoolExecutor(max_workers=10) as executor:
                futures = {executor.submit(self._analyze_single, t): t for t in tickers}

                for future in as_completed(futures):
                    result = future.result()
                    if result and result.overall_score >= 50:
                        results.append(result)
                    progress.update(task, advance=1)

        return results

    def _display_results(self, results: List[ShortTermSignal], title: str):
        if not results:
            self.console.print(f"\n[yellow]No {title.lower()} found[/yellow]")
            return

        self.console.print(f"\n[bold green]Found {len(results)} signals[/bold green]\n")

        table = Table(
            title=f"[bold cyan]{title}[/bold cyan]",
            show_header=True,
            header_style="bold cyan",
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
            score_color = (
                "green"
                if r.overall_score >= 70
                else "cyan"
                if r.overall_score >= 60
                else "yellow"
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
                f"[bold {score_color}]{r.overall_score:.0f}[/bold {score_color}]",
                signals_str,
                entry_str,
            )

        self.console.print(table)

        self._show_top_picks(results[:3])

    def _show_top_picks(self, results: List[ShortTermSignal]):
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

    def _ask_ai_analysis(self, results: List[ShortTermSignal]):
        if not results:
            return

        from utils.ai_helper import AIAnalysisHelper

        helper = AIAnalysisHelper()
        helper.analyze_short_term_results(results)
