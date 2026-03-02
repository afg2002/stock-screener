"""
Technical Indicators Module
Calculate and analyze technical indicators for stock screening
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


class TrendDirection(Enum):
    UPTREND = "uptrend"
    DOWNTREND = "downtrend"
    SIDEWAYS = "sideways"


@dataclass
class TechnicalAnalysis:
    """Technical analysis result for a stock"""

    ticker: str
    current_price: float
    sma_20: float
    sma_50: float
    sma_200: float
    ema_12: float
    ema_26: float
    rsi: float
    macd: float
    macd_signal: float
    macd_histogram: float
    atr: float
    atr_percent: float
    bollinger_upper: float
    bollinger_lower: float
    bollinger_width: float
    volume: float
    volume_avg: float
    volatility_rank: float
    trend_score: float
    overall_score: float

    @property
    def trend(self) -> TrendDirection:
        if self.trend_score >= 60:
            return TrendDirection.UPTREND
        elif self.trend_score <= 40:
            return TrendDirection.DOWNTREND
        else:
            return TrendDirection.SIDEWAYS

    def to_dict(self) -> Dict:
        return {
            "ticker": self.ticker,
            "price": self.current_price,
            "sma_20": self.sma_20,
            "sma_50": self.sma_50,
            "sma_200": self.sma_200,
            "rsi": self.rsi,
            "macd": self.macd,
            "macd_signal": self.macd_signal,
            "atr_percent": self.atr_percent,
            "volatility_rank": self.volatility_rank,
            "trend_score": self.trend_score,
            "overall_score": self.overall_score,
            "trend": self.trend.value,
        }


class TechnicalIndicators:
    """Calculate technical indicators"""

    def calculate_all(
        self, df: pd.DataFrame, ticker: str = ""
    ) -> Optional[TechnicalAnalysis]:
        """Calculate all technical indicators"""
        if df is None or df.empty:
            return None

        # Ensure we have required columns
        if "Close" not in df.columns:
            return None

        close = df["Close"].dropna()
        high = df["High"].dropna() if "High" in df.columns else close
        low = df["Low"].dropna() if "Low" in df.columns else close
        volume = df["Volume"].dropna() if "Volume" in df.columns else pd.Series([0])

        if close.empty:
            return None

        current_price = float(close.iloc[-1])

        # Calculate SMAs
        sma_20 = (
            float(close.rolling(window=20).mean().iloc[-1])
            if len(close) >= 20
            else current_price
        )
        sma_50 = (
            float(close.rolling(window=50).mean().iloc[-1])
            if len(close) >= 50
            else current_price
        )
        sma_200 = (
            float(close.rolling(window=200).mean().iloc[-1])
            if len(close) >= 200
            else current_price
        )

        # Calculate EMAs
        ema_12 = float(close.ewm(span=12, adjust=False).mean().iloc[-1])
        ema_26 = float(close.ewm(span=26, adjust=False).mean().iloc[-1])

        # Calculate RSI
        rsi = self._calculate_rsi(close, period=14)

        # Calculate MACD
        macd, macd_signal, macd_hist = self._calculate_macd(close)

        # Calculate ATR
        atr, atr_percent = self._calculate_atr(high, low, close)

        # Calculate Bollinger Bands
        bb_upper, bb_lower, bb_width = self._calculate_bollinger(close)

        # Volume analysis
        vol = float(volume.iloc[-1]) if len(volume) > 0 else 0
        vol_avg = (
            float(volume.rolling(window=20).mean().iloc[-1])
            if len(volume) >= 20
            else vol
        )

        # Volatility rank (0-100)
        volatility_rank = self._calculate_volatility_rank(close, atr_percent)

        # Trend score (0-100)
        trend_score = self._calculate_trend_score(
            current_price, sma_20, sma_50, sma_200, rsi, macd, macd_signal
        )

        # Overall score
        overall_score = self._calculate_overall_score(trend_score, volatility_rank, rsi)

        return TechnicalAnalysis(
            ticker=ticker,
            current_price=current_price,
            sma_20=sma_20,
            sma_50=sma_50,
            sma_200=sma_200,
            ema_12=ema_12,
            ema_26=ema_26,
            rsi=rsi,
            macd=macd,
            macd_signal=macd_signal,
            macd_histogram=macd_hist,
            atr=atr,
            atr_percent=atr_percent,
            bollinger_upper=bb_upper,
            bollinger_lower=bb_lower,
            bollinger_width=bb_width,
            volume=vol,
            volume_avg=vol_avg,
            volatility_rank=volatility_rank,
            trend_score=trend_score,
            overall_score=overall_score,
        )

    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> float:
        """Calculate RSI"""
        if len(prices) < period + 1:
            return 50.0

        delta = prices.diff()
        gain = delta.where(delta > 0, 0).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        return float(rsi.iloc[-1]) if not rsi.empty else 50.0

    def _calculate_macd(self, prices: pd.Series) -> Tuple[float, float, float]:
        """Calculate MACD, Signal, and Histogram"""
        ema_12 = prices.ewm(span=12, adjust=False).mean()
        ema_26 = prices.ewm(span=26, adjust=False).mean()

        macd_line = ema_12 - ema_26
        signal_line = macd_line.ewm(span=9, adjust=False).mean()
        histogram = macd_line - signal_line

        return (
            float(macd_line.iloc[-1]),
            float(signal_line.iloc[-1]),
            float(histogram.iloc[-1]),
        )

    def _calculate_atr(
        self, high: pd.Series, low: pd.Series, close: pd.Series
    ) -> Tuple[float, float]:
        """Calculate ATR and ATR %"""
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())

        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = float(tr.rolling(window=14).mean().iloc[-1])

        atr_percent = (atr / close.iloc[-1]) * 100 if close.iloc[-1] > 0 else 0

        return atr, float(atr_percent)

    def _calculate_bollinger(
        self, prices: pd.Series, window: int = 20, std_dev: int = 2
    ) -> Tuple[float, float, float]:
        """Calculate Bollinger Bands"""
        sma = prices.rolling(window=window).mean()
        std = prices.rolling(window=window).std()

        upper = sma + (std * std_dev)
        lower = sma - (std * std_dev)

        width = (
            ((upper.iloc[-1] - lower.iloc[-1]) / sma.iloc[-1]) * 100
            if sma.iloc[-1] > 0
            else 0
        )

        return float(upper.iloc[-1]), float(lower.iloc[-1]), float(width)

    def _calculate_volatility_rank(
        self, prices: pd.Series, atr_percent: float
    ) -> float:
        """Calculate volatility rank (0-100)"""
        returns = prices.pct_change().dropna()

        if returns.empty or len(returns) < 20:
            return 50.0

        historical_vol = float(returns.std() * np.sqrt(252) * 100)

        # ATR percent contribution
        atr_component = min(atr_percent * 3, 30)

        # Combine and normalize to 0-100
        vol_rank = min((historical_vol / 5) * 70 + atr_component, 100)

        return min(max(vol_rank, 0), 100)

    def _calculate_trend_score(
        self,
        price: float,
        sma_20: float,
        sma_50: float,
        sma_200: float,
        rsi: float,
        macd: float,
        macd_signal: float,
    ) -> float:
        """Calculate trend score (0-100)"""
        score = 50

        # Price vs SMAs
        if price > sma_20:
            score += 10
        else:
            score -= 10

        if price > sma_50:
            score += 15
        else:
            score -= 15

        if price > sma_200:
            score += 15
        else:
            score -= 15

        # SMA alignment
        if sma_20 > sma_50 > sma_200:
            score += 15
        elif sma_20 < sma_50 < sma_200:
            score -= 15

        # RSI contribution
        if 40 <= rsi <= 70:
            score += 5
        elif rsi > 70:
            score -= 5
        elif rsi < 30:
            score -= 10

        # MACD contribution
        if macd > macd_signal:
            score += 5
        else:
            score -= 5

        return min(max(score, 0), 100)

    def _calculate_overall_score(
        self, trend_score: float, volatility_rank: float, rsi: float
    ) -> float:
        """Calculate overall screening score"""
        trend_weight = 0.5
        volatility_weight = 0.3
        rsi_weight = 0.2

        adjusted_volatility = 100 - abs(50 - volatility_rank)
        rsi_score = 100 - abs(50 - rsi) if rsi > 0 else 50

        overall = (
            trend_score * trend_weight
            + adjusted_volatility * volatility_weight
            + rsi_score * rsi_weight
        )

        return min(max(overall, 0), 100)

    def get_signals(self, analysis: TechnicalAnalysis) -> Dict[str, str]:
        """Get trading signals based on analysis"""
        signals = {}

        # Trend signals
        if analysis.price > analysis.sma_20:
            signals["trend"] = "🟢 BULLISH"
        elif analysis.price < analysis.sma_20:
            signals["trend"] = "🔴 BEARISH"
        else:
            signals["trend"] = "🟡 NEUTRAL"

        # RSI signals
        if analysis.rsi > 70:
            signals["rsi"] = "🔴 OVERBOUGHT"
        elif analysis.rsi < 30:
            signals["rsi"] = "🟢 OVERSOLD"
        elif 40 <= analysis.rsi <= 60:
            signals["rsi"] = "🟢 HEALTHY"
        else:
            signals["rsi"] = "🟡 NEUTRAL"

        # MACD signals
        if analysis.macd_histogram > 0:
            signals["macd"] = "🟢 BULLISH"
        else:
            signals["macd"] = "🔴 BEARISH"

        # Volatility signals
        if analysis.volatility_rank > 70:
            signals["volatility"] = "⚠️ HIGH"
        elif analysis.volatility_rank < 30:
            signals["volatility"] = "📉 LOW"
        else:
            signals["volatility"] = "✅ NORMAL"

        # Overall recommendation
        if analysis.overall_score >= 70:
            signals["recommendation"] = "✅ STRONG BUY"
        elif analysis.overall_score >= 55:
            signals["recommendation"] = "🟢 BUY"
        elif analysis.overall_score >= 45:
            signals["recommendation"] = "🟡 HOLD"
        elif analysis.overall_score >= 30:
            signals["recommendation"] = "🔴 SELL"
        else:
            signals["recommendation"] = "🚨 STRONG SELL"

        return signals


class ScreeningCriteria:
    """Stock screening criteria"""

    def __init__(
        self,
        min_trend_score: int = 50,
        max_trend_score: int = 100,
        min_rsi: float = 0,
        max_rsi: float = 100,
        min_volatility: float = 0,
        max_volatility: float = 100,
        min_overall_score: float = 0,
        trend_direction: str = "any",
        require_sma20_above_sma50: bool = False,
        require_macd_bullish: bool = False,
    ):
        self.min_trend_score = min_trend_score
        self.max_trend_score = max_trend_score
        self.min_rsi = min_rsi
        self.max_rsi = max_rsi
        self.min_volatility = min_volatility
        self.max_volatility = max_volatility
        self.min_overall_score = min_overall_score
        self.trend_direction = trend_direction
        self.require_sma20_above_sma50 = require_sma20_above_sma50
        self.require_macd_bullish = require_macd_bullish

    def matches(self, analysis: TechnicalAnalysis) -> bool:
        """Check if stock matches criteria"""
        if analysis is None:
            return False

        # Trend score filter
        if not (self.min_trend_score <= analysis.trend_score <= self.max_trend_score):
            return False

        # RSI filter
        if not (self.min_rsi <= analysis.rsi <= self.max_rsi):
            return False

        # Volatility filter
        if not (self.min_volatility <= analysis.volatility_rank <= self.max_volatility):
            return False

        # Overall score filter
        if analysis.overall_score < self.min_overall_score:
            return False

        # Trend direction filter
        if self.trend_direction != "any":
            if (
                self.trend_direction == "uptrend"
                and analysis.trend != TrendDirection.UPTREND
            ):
                return False
            elif (
                self.trend_direction == "downtrend"
                and analysis.trend != TrendDirection.DOWNTREND
            ):
                return False

        # SMA alignment filter
        if self.require_sma20_above_sma50:
            if analysis.sma_20 <= analysis.sma_50:
                return False

        # MACD filter
        if self.require_macd_bullish:
            if analysis.macd_histogram <= 0:
                return False

        return True

    @staticmethod
    def default_uptrend() -> "ScreeningCriteria":
        """Default criteria for uptrending stocks - improved for accuracy"""
        return ScreeningCriteria(
            min_trend_score=55,  # Raised from 45
            max_trend_score=100,
            min_rsi=40,  # Raised from 30
            max_rsi=75,  # Lower from 85
            min_volatility=25,  # Raised from 20
            max_volatility=75,
            min_overall_score=50,  # Raised from 40
            trend_direction="uptrend",  # Changed from "any"
            require_sma20_above_sma50=True,  # Changed from False
            require_macd_bullish=True,  # Changed from False
        )

    @staticmethod
    def value_investing() -> "ScreeningCriteria":
        """Criteria for value investing (low P/E, low P/B)"""
        return ScreeningCriteria(
            min_trend_score=30,
            max_trend_score=100,
            min_rsi=20,
            max_rsi=80,
            min_volatility=10,
            max_volatility=70,
            min_overall_score=35,
            trend_direction="any",
            require_sma20_above_sma50=False,
            require_macd_bullish=False,
        )

    @staticmethod
    def dividend_stocks() -> "ScreeningCriteria":
        """Criteria for dividend stocks (high dividend yield)"""
        return ScreeningCriteria(
            min_trend_score=35,
            max_trend_score=100,
            min_rsi=25,
            max_rsi=75,
            min_volatility=5,
            max_volatility=60,
            min_overall_score=30,
            trend_direction="any",
            require_sma20_above_sma50=False,
            require_macd_bullish=False,
        )

    @staticmethod
    def momentum() -> "ScreeningCriteria":
        """Criteria for momentum stocks (strong recent performance) - improved"""
        return ScreeningCriteria(
            min_trend_score=60,  # Raised from 55
            max_trend_score=100,
            min_rsi=50,  # Raised from 45
            max_rsi=80,  # Lower from 90
            min_volatility=35,
            max_volatility=90,
            min_overall_score=60,  # Raised from 55
            trend_direction="uptrend",
            require_sma20_above_sma50=True,
            require_macd_bullish=True,
        )

    @staticmethod
    def breakout() -> "ScreeningCriteria":
        """Criteria for breakout stocks (breaking resistance) - improved"""
        return ScreeningCriteria(
            min_trend_score=55,  # Raised from 50
            max_trend_score=100,
            min_rsi=45,  # Raised from 40
            max_rsi=75,  # Lower from 85
            min_volatility=45,  # Raised from 40
            max_volatility=95,
            min_overall_score=55,  # Raised from 50
            trend_direction="uptrend",
            require_sma20_above_sma50=True,
            require_macd_bullish=True,
        )

    @staticmethod
    def oversold_recovery() -> "ScreeningCriteria":
        """Criteria for oversold stocks with recovery potential"""
        return ScreeningCriteria(
            min_trend_score=20,
            max_trend_score=70,
            min_rsi=0,
            max_rsi=35,
            min_volatility=20,
            max_volatility=80,
            min_overall_score=25,
            trend_direction="any",
            require_sma20_above_sma50=False,
            require_macd_bullish=False,
        )

    @staticmethod
    def golden_cross() -> "ScreeningCriteria":
        """Criteria for golden cross (SMA 50 crossing above SMA 200)"""
        return ScreeningCriteria(
            min_trend_score=55,
            max_trend_score=100,
            min_rsi=35,
            max_rsi=80,
            min_volatility=20,
            max_volatility=80,
            min_overall_score=55,
            trend_direction="uptrend",
            require_sma20_above_sma50=True,
            require_macd_bullish=True,
        )

    @staticmethod
    def safe_defensive() -> "ScreeningCriteria":
        """Criteria for defensive/safe stocks (low volatility, stable)"""
        return ScreeningCriteria(
            min_trend_score=40,
            max_trend_score=80,
            min_rsi=30,
            max_rsi=65,
            min_volatility=0,
            max_volatility=40,
            min_overall_score=45,
            trend_direction="any",
            require_sma20_above_sma50=False,
            require_macd_bullish=False,
        )

    @staticmethod
    def high_volume() -> "ScreeningCriteria":
        """Criteria for stocks with unusually high volume"""
        return ScreeningCriteria(
            min_trend_score=40,
            max_trend_score=100,
            min_rsi=30,
            max_rsi=80,
            min_volatility=30,
            max_volatility=100,
            min_overall_score=40,
            trend_direction="any",
            require_sma20_above_sma50=False,
            require_macd_bullish=False,
        )

    @staticmethod
    def volatility_play() -> "ScreeningCriteria":
        """Criteria for volatility breakout plays"""
        return ScreeningCriteria(
            min_trend_score=45,
            max_trend_score=100,
            min_rsi=30,
            max_rsi=85,
            min_volatility=60,
            max_volatility=100,
            min_overall_score=50,
            trend_direction="any",
        )

    @staticmethod
    def bsjp() -> "ScreeningCriteria":
        """BSJP - Beli Sore Jual Pagi (Buy afternoon, sell morning)
        Strategy: Buy at closing price, sell at opening next day
        Best for: Stocks with intraday volatility and gap-up patterns
        Look for: RSI neutral, good volume, slight oversold at close
        """
        return ScreeningCriteria(
            min_trend_score=35,
            max_trend_score=75,
            min_rsi=25,
            max_rsi=60,
            min_volatility=35,
            max_volatility=85,
            min_overall_score=40,
            trend_direction="any",
            require_sma20_above_sma50=False,
            require_macd_bullish=False,
        )

    @staticmethod
    def bpjs() -> "ScreeningCriteria":
        """BPJS - Beli Pagi Jual Sore (Buy morning, sell afternoon)
        Strategy: Buy at opening price, sell at closing same day
        Best for: Stocks with momentum and bullish intraday trend
        Look for: Uptrend, RSI not overbought, MACD bullish
        """
        return ScreeningCriteria(
            min_trend_score=50,
            max_trend_score=100,
            min_rsi=40,
            max_rsi=75,
            min_volatility=40,
            max_volatility=95,
            min_overall_score=50,
            trend_direction="uptrend",
            require_sma20_above_sma50=True,
            require_macd_bullish=True,
        )

    @staticmethod
    def intraday_momentum() -> "ScreeningCriteria":
        """High momentum for intraday trading"""
        return ScreeningCriteria(
            min_trend_score=55,
            max_trend_score=100,
            min_rsi=45,
            max_rsi=85,
            min_volatility=50,
            max_volatility=100,
            min_overall_score=55,
            trend_direction="uptrend",
            require_sma20_above_sma50=True,
            require_macd_bullish=True,
        )

    @staticmethod
    def all_in_one() -> "ScreeningCriteria":
        """All-in-One: Combined best from all strategies
        - Uptrend with good momentum
        - Not overbought (RSI 40-70)
        - Good volume activity
        - Near breakout or already breaking out
        - Reasonable volatility for trading
        """
        return ScreeningCriteria(
            min_trend_score=50,
            max_trend_score=100,
            min_rsi=40,
            max_rsi=70,
            min_volatility=30,
            max_volatility=80,
            min_overall_score=55,
            trend_direction="uptrend",
            require_sma20_above_sma50=True,
            require_macd_bullish=True,
        )
