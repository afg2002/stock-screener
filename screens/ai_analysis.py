"""
AI Analysis Module - OpenRouter Integration with Contextual & Interactive Features
Provides AI-powered stock analysis using OpenRouter API with conversation history
"""

import os
import json
import requests
from typing import List, Dict, Optional
from rich.console import Console
from rich.panel import Panel
from rich import print
from dataclasses import dataclass, field
from datetime import datetime
from utils.prompt_manager import PromptManager


@dataclass
class ConversationMessage:
    role: str
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    stock_context: List[str] = field(default_factory=list)


class OpenRouterClient:
    """OpenRouter API client with auto model selection and Groq support"""

    MODELS = {
        "fast": {
            "id": "meta-llama/llama-3.2-3b-instruct:free",
            "name": "Llama 3.2 3B (Free)",
            "description": "Fast & free",
        },
        "balanced": {
            "id": "meta-llama/llama-3.1-8b-instruct",
            "name": "Llama 3.1 8B (Balanced)",
            "description": "Good balance of speed and quality",
        },
        "quality": {
            "id": "openai/gpt-4o-mini",
            "name": "GPT-4o Mini (Quality)",
            "description": "Higher quality, slightly slower",
        },
        "best": {
            "id": "anthropic/claude-3.5-sonnet",
            "name": "Claude 3.5 (Best)",
            "description": "Best quality, slower",
        },
        "custom": {
            "id": "",
            "name": "Custom Model",
            "description": "Use model from settings.json",
        },
    }

    GROQ_MODELS = {
        "llama-3.3-70b-versatile": {
            "name": "Llama 3.3 70B (Groq)",
            "description": "Fast inference, free tier available",
        },
        "llama-3.1-70b-versatile": {
            "name": "Llama 3.1 70B (Groq)",
            "description": "Large model, fast",
        },
        "llama-3.1-8b-instant": {
            "name": "Llama 3.1 8B (Groq)",
            "description": "Fast & lightweight",
        },
        "mixtral-8x7b-32768": {
            "name": "Mixtral 8x7B (Groq)",
            "description": "Expert mixture, good quality",
        },
        "gemma2-9b-it": {
            "name": "Gemma 2 9B (Groq)",
            "description": "Google's model on Groq",
        },
    }

    OPENAI_MODELS = {
        "gpt-4o": {
            "name": "GPT-4o",
            "description": "OpenAI's flagship model",
        },
        "gpt-4o-mini": {
            "name": "GPT-4o Mini",
            "description": "Fast & cheap",
        },
        "gpt-4-turbo": {
            "name": "GPT-4 Turbo",
            "description": "Fast GPT-4 variant",
        },
        "gpt-3.5-turbo": {
            "name": "GPT-3.5 Turbo",
            "description": "Fast & affordable",
        },
        "o1-preview": {
            "name": "o1 Preview",
            "description": "OpenAI reasoning model",
        },
        "o1-mini": {
            "name": "o1 Mini",
            "description": "Fast reasoning model",
        },
    }

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or self._get_api_key()
        self.base_url = "https://openrouter.ai/api/v1"
        self.groq_base_url = "https://api.groq.com/openai/v1"
        self.openai_base_url = "https://api.openai.com/v1"
        self.selected_model, self.custom_model_id = self._get_model_from_settings()
        self.api_provider = self._get_api_provider()

    def _get_api_provider(self) -> str:
        """Get API provider from settings"""
        settings_file = "./settings.json"
        if os.path.exists(settings_file):
            try:
                with open(settings_file, "r") as f:
                    settings = json.load(f)
                    return settings.get("ai_api_provider", "openrouter")
            except:
                pass
        return "openrouter"

    def _get_groq_api_key(self) -> str:
        """Get Groq API key from settings"""
        settings_file = "./settings.json"
        if os.path.exists(settings_file):
            try:
                with open(settings_file, "r") as f:
                    settings = json.load(f)
                    key = settings.get("groq_api_key", "")
                    if key:
                        return key
            except:
                pass
        return os.environ.get("GROQ_API_KEY", "")

    def _get_openai_api_key(self) -> str:
        """Get OpenAI API key from settings"""
        settings_file = "./settings.json"
        if os.path.exists(settings_file):
            try:
                with open(settings_file, "r") as f:
                    settings = json.load(f)
                    key = settings.get("openai_api_key", "")
                    if key:
                        return key
            except:
                pass
        return os.environ.get("OPENAI_API_KEY", "")

    def _get_api_key(self) -> str:
        settings_file = "./settings.json"
        provider = self._get_api_provider()

        if provider == "groq":
            key = self._get_groq_api_key()
            if key:
                return key
        elif provider == "openai":
            key = self._get_openai_api_key()
            if key:
                return key

        if os.path.exists(settings_file):
            try:
                with open(settings_file, "r") as f:
                    settings = json.load(f)
                    key = settings.get("openrouter_api_key", "")
                    if key:
                        return key
            except:
                pass
        return os.environ.get("OPENROUTER_API_KEY", "")

    def _get_model_from_settings(self) -> tuple:
        """Get model selection from settings.json"""
        settings_file = "./settings.json"
        if os.path.exists(settings_file):
            try:
                with open(settings_file, "r") as f:
                    settings = json.load(f)
                    ai_model = settings.get("ai_model", "custom")
                    custom_id = settings.get("custom_model_id", "")
                    return ai_model, custom_id
            except:
                pass
        return "custom", ""

    def _get_custom_model_id(self) -> str:
        return self.custom_model_id

    def set_model(self, model_type: str = "balanced"):
        if model_type in self.MODELS:
            self.selected_model = model_type
        elif "/" in model_type:
            self.selected_model = "custom"
            self.custom_model_id = model_type

    def get_available_models(self) -> List[Dict]:
        return list(self.MODELS.values())

    def get_model_id(self) -> str:
        if self.selected_model == "custom":
            return self.custom_model_id
        return self.MODELS.get(self.selected_model, self.MODELS["custom"])["id"]

    def _get_model_id(self) -> str:
        """Get the model ID based on API provider"""
        if self.api_provider == "groq":
            settings_file = "./settings.json"
            if os.path.exists(settings_file):
                try:
                    with open(settings_file, "r") as f:
                        settings = json.load(f)
                        model_id = settings.get(
                            "groq_model_id", "llama-3.3-70b-versatile"
                        )
                        if model_id == "custom":
                            # Use custom model ID
                            custom_id = settings.get("groq_custom_model_id", "")
                            if custom_id:
                                return custom_id
                            return "llama-3.3-70b-versatile"
                        elif model_id:
                            return model_id
                except:
                    pass
            return "llama-3.3-70b-versatile"

        elif self.api_provider == "openai":
            settings_file = "./settings.json"
            if os.path.exists(settings_file):
                try:
                    with open(settings_file, "r") as f:
                        settings = json.load(f)
                        model_id = settings.get("openai_model_id", "gpt-4o-mini")
                        if model_id == "custom":
                            # Use custom model ID
                            custom_id = settings.get("openai_custom_model_id", "")
                            if custom_id:
                                return custom_id
                            return "gpt-4o-mini"
                        elif model_id:
                            return model_id
                except:
                    pass
            return "gpt-4o-mini"

        else:
            # OpenRouter
            if self.selected_model == "custom" and self.custom_model_id:
                return self.custom_model_id
            return self.MODELS.get(self.selected_model, self.MODELS["fast"])["id"]

    def chat(
        self,
        messages: List[Dict],
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2048,
        max_retries: int = 3,
    ) -> Optional[str]:
        if not self.api_key:
            print("[yellow]API key not set. Configure in Settings.[/yellow]")
            return None

        model_id = model or self._get_model_id()

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        payload = {
            "model": model_id,
            "messages": full_messages,
            "max_tokens": max_tokens,
            "temperature": 0.7,
        }

        # Choose base URL based on provider
        if self.api_provider == "groq":
            base_url = self.groq_base_url
        elif self.api_provider == "openai":
            base_url = self.openai_base_url
        else:
            base_url = self.base_url
            headers["HTTP-Referer"] = "https://stock-screener.local"
            headers["X-Title"] = "Stock Screener CLI"

        for attempt in range(max_retries):
            try:
                response = requests.post(
                    f"{base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=120,
                )

                if response.status_code == 200:
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                    return self._clean_response(content)
                elif response.status_code == 429:
                    wait_time = min(2**attempt, 10)
                    print(
                        f"[yellow]Rate limited. Retrying in {wait_time}s... ({attempt + 1}/{max_retries})[/yellow]"
                    )
                    import time

                    time.sleep(wait_time)
                    continue
                else:
                    error_text = response.text
                    if "rate-limited" in error_text.lower():
                        wait_time = min(2**attempt, 10)
                        print(
                            f"[yellow]Rate limited. Retrying in {wait_time}s... ({attempt + 1}/{max_retries})[/yellow]"
                        )
                        import time

                        time.sleep(wait_time)
                        continue
                    print(
                        f"[red]API Error: {response.status_code} - {error_text[:200]}[/red]"
                    )
                    return None
            except Exception as e:
                if attempt < max_retries - 1:
                    print(
                        f"[yellow]Error. Retrying... ({attempt + 1}/{max_retries})[/yellow]"
                    )
                    continue
                print(f"[red]Error: {e}[/red]")
                return None

        print("[red]Max retries reached. Please try again later.[/red]")
        return None

    def _clean_response(self, content: str) -> str:
        """Clean AI response from garbage/hallucinated text"""
        import re

        if not content:
            return content

        lines = content.split("\n")
        cleaned_lines = []

        garbage_patterns = [
            r'^\.p\s*["\']',
            r'^\.\w+\s*["\']',
            r"^[A-Z][a-z]*[A-Z]",  # camelCase at start
            r"^\[\w+\]",
            r"^\([A-Z][a-z]*\s*[A-Z]",
            r"^\*\.[a-z]+",
            r"^[a-z]+[A-Z][a-z]+[A-Z]",  # mixed case garbage
        ]

        for line in lines:
            line = line.strip()

            is_garbage = False
            for pattern in garbage_patterns:
                if re.match(pattern, line):
                    is_garbage = True
                    break

            if not is_garbage and line:
                if len(line) > 5 or line in ["", " ", "-", "*", "**"]:
                    words = line.split()
                    random_word_count = sum(
                        1
                        for w in words
                        if any(
                            c.isupper() and i > 0 and w[i - 1].islower()
                            for i, c in enumerate(w)
                        )
                        or any(c in w for c in ["@", "$", "%", "&", "[]", "{}"])
                    )

                    if random_word_count <= len(words) * 0.3:
                        cleaned_lines.append(line)

        result = "\n".join(cleaned_lines)

        garbage_blocks = [
            r'\.p\s*["\'][^"\']*["\'].*?(?=\n\n|\n[A-Z]|\n\*\*|$)',
            r"\[[A-Z][a-z]+\][^\n]*",
        ]

        for pattern in garbage_blocks:
            result = re.sub(pattern, "", result, flags=re.DOTALL)

        result = re.sub(r"\n{3,}", "\n\n", result)

        return result.strip()


class AIAnalysis:
    """AI-powered stock analysis"""

    def __init__(self):
        self.console = Console()
        self.client = OpenRouterClient()
        self.prompt_manager = self._get_prompt_manager()
        self.system_prompt = self.prompt_manager.get_system_prompt()

    def _get_prompt_manager(self):
        from utils.prompt_manager import PromptManager

        return PromptManager()

    def check_api_key(self) -> bool:
        if not self.client.api_key:
            print("\n[yellow]OpenRouter API key not found![/yellow]")
            print("[dim]Configure in Settings > AI Settings[/dim]")
            return False
        return True

    def analyze_stocks(self, stocks: List, model_type: Optional[str] = None):
        if not self.check_api_key():
            return

        # Use model from settings.json if not specified
        if model_type is not None:
            self.client.set_model(model_type)

        for stock in stocks:
            print(f"\n[bold cyan]Analyzing {stock.ticker}...[/bold cyan]")
            analysis = self._generate_analysis(stock)
            self._display_analysis(analysis, stock.ticker)

    def _generate_analysis(self, stock) -> str:
        stock_data = {
            "ticker": stock.ticker,
            "price": stock.current_price,
            "sma_20": stock.sma_20,
            "sma_50": stock.sma_50,
            "sma_200": stock.sma_200,
            "rsi": stock.rsi,
            "macd": stock.macd,
            "macd_signal": stock.macd_signal,
            "trend": stock.trend.value,
            "trend_score": stock.trend_score,
            "overall_score": stock.overall_score,
        }

        prompt = self.prompt_manager.get_stock_analysis_prompt(stock_data)

        from utils.news_scraper import NewsScraper

        news_scraper = NewsScraper()
        news = news_scraper.get_news_for_ticker(stock.ticker, max_news=3)

        if news:
            news_context = news_scraper.format_news_for_prompt(news, max_news=3)
            prompt = f"{prompt}\n\n{news_context}"

        messages = [{"role": "user", "content": prompt}]
        return (
            self.client.chat(messages, system_prompt=self.system_prompt)
            or "AI analysis unavailable."
        )

    def _display_analysis(self, analysis: str, ticker: str):
        print("\n")
        print(
            Panel(
                analysis,
                title=f"[bold cyan]AI Analysis - {ticker}[/bold cyan]",
                border_style="cyan",
                padding=(1, 2),
            )
        )

        try:
            from utils.news_scraper import NewsScraper

            scraper = NewsScraper()
            news = scraper.get_news_for_ticker(ticker, max_news=3)
            if news:
                print("\n[bold cyan]Berita Terkait (Top 3):[/bold cyan]")
                for n in news[:3]:
                    title = (
                        n["title"][:65] + "..." if len(n["title"]) > 65 else n["title"]
                    )
                    date_info = f"{n['date']} ({n.get('date_full', n['date'])})"
                    print(f"  * {title}")
                    print(f"    [dim]{n['source']} | {date_info}[/dim]")
        except Exception as e:
            print(f"[dim]News unavailable: {e}[/dim]")

    def compare_stocks(self, stocks: List) -> Optional[str]:
        """Compare multiple stocks and provide recommendations"""
        if not stocks:
            return None

        if not self.check_api_key():
            return None

        stock_data = []
        for stock in stocks:
            stock_data.append(
                {
                    "ticker": stock.ticker,
                    "price": stock.current_price,
                    "rsi": stock.rsi,
                    "trend": stock.trend.value,
                    "trend_score": stock.trend_score,
                    "overall_score": stock.overall_score,
                    "sma_20": stock.sma_20,
                    "sma_50": stock.sma_50,
                    "sma_200": stock.sma_200,
                }
            )

        prompt = f"""Bandingkan saham-saham berikut dan berikan rekomendasi:

{chr(10).join([f"{s['ticker']}: Price {s['price']:,.0f}, RSI {s['rsi']:.1f}, Trend {s['trend']} (Score: {s['overall_score']:.0f})" for s in stock_data])}

Berikan:
1. Perbandingan singkat setiap saham
2. Mana yang PALING BAGUS untuk jangka pendek dan kenapa
3. Mana yang PALING BAGUS untuk jangka panjang dan kenapa
4. Risk warning untuk masing-masing

Jawab dalam bahasa Indonesia."""

        response = self.client.chat(
            [{"role": "user", "content": prompt}], system_prompt=self.system_prompt
        )

        return response


class AIAssistant:
    """Interactive AI Assistant with conversation history and stock context"""

    MAX_HISTORY = 20

    def __init__(self):
        self.console = Console()
        self.ai = AIAnalysis()
        self.conversation_history: List[ConversationMessage] = []
        self.last_fetched_stocks: Dict[str, Dict] = {}
        self.prompt_manager = PromptManager()

    def _get_smart_system_prompt(self) -> str:
        return self.prompt_manager.get_system_prompt()

    def _extract_tickers(self, text: str) -> List[str]:
        """Extract potential stock tickers from text and validate against IDX"""
        import re

        # Common Indonesian words that are definitely NOT tickers
        # Only include words that are NOT valid stock tickers
        exclude_words = {
            "SAYA",
            "DENG",
            "DAN",
            "UNTUK",
            "DARI",
            "YANG",
            "INI",
            "ITU",
            "THAT",
            "WHAT",
            "WITH",
            "THIS",
            "YOUR",
            "FROM",
            "HAVE",
            "DOES",
            "BAGAIMANA",
            "TENTANG",
            "APAKAH",
            "ADALAH",
            "DAPAT",
            "BISA",
            "AKAN",
            "KETIKA",
            "DIMANA",
            "SIAPA",
            "KENAPA",
            "MENGAPA",
            "SEPERTI",
            "TERSEBUT",
            "BERAPA",
            "ANALYZE",
            "COMPARE",
            "BANDINGKAN",
            "MOVERS",
            "STOCK",
            "SAHAM",
            "HARGA",
            "BELI",
            "JUAL",
            "MAU",
            "SAMA",
            "LEBIH",
            "BAGUS",
            "BURUK",
            "TURUN",
            "WAJAR",
            "GIMANA",
            "KALAU",
            "KALO",
            "TERUS",
            "TRUS",
            "MANA",
            "KAPAN",
            "MENGAPA",
            "KENAPA",
        }

        patterns = [
            r"\b([A-Z]{4})\.JK\b",
            r"\b([A-Z]{4})\b",
        ]

        potential_tickers = set()
        text_upper = text.upper()

        for pattern in patterns:
            matches = re.findall(pattern, text_upper)
            for m in matches:
                if len(m) == 4 and m not in exclude_words:
                    potential_tickers.add(f"{m}.JK")

        if not potential_tickers:
            return []

        # Validate against actual IDX tickers
        try:
            from data.data_provider import DataProvider

            valid_tickers = set(DataProvider.get_all_indonesian_tickers())
            return [t for t in potential_tickers if t in valid_tickers]
        except:
            # If can't load IDX list, return potential tickers
            return list(potential_tickers)

    def _fetch_stock_context(self, tickers: List[str]) -> Dict:
        from data.data_provider import DataProvider
        from indicators.technical import TechnicalIndicators
        from utils.news_scraper import NewsScraper
        from concurrent.futures import ThreadPoolExecutor, as_completed

        dp = DataProvider()
        indicators = TechnicalIndicators()
        context = {"stocks": [], "news": [], "error": None}

        def fetch_single(ticker: str):
            try:
                info = dp.get_stock_info(ticker)
                if not info:
                    return None

                df = dp.get_historical_data(ticker, period="3mo")
                analysis = None
                if df is not None and not df.empty:
                    analysis = indicators.calculate_all(df, ticker)

                stock_data = {
                    "ticker": ticker,
                    "price": info.get("price", 0),
                    "previous_close": info.get("previous_close", 0),
                    "day_high": info.get("day_high", 0),
                    "day_low": info.get("day_low", 0),
                    "volume": info.get("volume", 0),
                    "52w_high": info.get("52w_high", 0),
                    "52w_low": info.get("52w_low", 0),
                }

                if analysis:
                    stock_data.update(
                        {
                            "rsi": round(analysis.rsi, 2),
                            "macd": round(analysis.macd, 4),
                            "macd_signal": round(analysis.macd_signal, 4),
                            "sma_20": round(analysis.sma_20, 0),
                            "sma_50": round(analysis.sma_50, 0),
                            "sma_200": round(analysis.sma_200, 0),
                            "trend": analysis.trend.value,
                            "trend_score": round(analysis.trend_score, 1),
                            "overall_score": round(analysis.overall_score, 1),
                            "volatility": round(analysis.atr_percent, 2),
                        }
                    )

                return stock_data
            except Exception:
                return None

        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(fetch_single, t): t for t in tickers[:5]}
            for future in as_completed(futures):
                result = future.result()
                if result:
                    context["stocks"].append(result)
                    self.last_fetched_stocks[result["ticker"]] = result

        if tickers:
            try:
                news_scraper = NewsScraper()
                all_news = []
                for ticker in tickers[:3]:
                    news = news_scraper.get_news_for_ticker(ticker, max_news=2)
                    all_news.extend(news)
                context["news"] = all_news[:5]
            except:
                pass

        return context

    def _build_contextual_prompt(self, question: str, new_context: Dict) -> str:
        prompt_parts = [question]

        if new_context.get("stocks"):
            prompt_parts.append("\n\n=== DATA SAHAM REAL-TIME ===")
            for s in new_context["stocks"]:
                change_pct = (
                    ((s["price"] - s["previous_close"]) / s["previous_close"] * 100)
                    if s["previous_close"] > 0
                    else 0
                )
                prompt_parts.append(f"\n{s['ticker']}:")
                prompt_parts.append(
                    f"  Harga: {s['price']:,.0f} IDR ({change_pct:+.2f}%)"
                )
                prompt_parts.append(
                    f"  Range Hari Ini: {s['day_low']:,.0f} - {s['day_high']:,.0f}"
                )
                prompt_parts.append(f"  Volume: {s['volume']:,.0f}")
                prompt_parts.append(
                    f"  Range 52 Minggu: {s['52w_low']:,.0f} - {s['52w_high']:,.0f}"
                )

                if s.get("rsi"):
                    prompt_parts.append(f"  === INDIKATOR TEKNIKAL ===")
                    prompt_parts.append(
                        f"  RSI (14): {s['rsi']} {'(OVERSOLD)' if s['rsi'] < 30 else '(OVERBOUGHT)' if s['rsi'] > 70 else ''}"
                    )
                    prompt_parts.append(
                        f"  MACD: {s['macd']} vs Signal {s['macd_signal']} {'(BULLISH)' if s['macd'] > s['macd_signal'] else '(BEARISH)'}"
                    )
                    prompt_parts.append(f"  SMA 20: {s['sma_20']:,.0f}")
                    prompt_parts.append(f"  SMA 50: {s['sma_50']:,.0f}")
                    prompt_parts.append(f"  SMA 200: {s['sma_200']:,.0f}")
                    prompt_parts.append(
                        f"  Trend: {s['trend'].upper()} (Score: {s['trend_score']}/100)"
                    )
                    prompt_parts.append(f"  Overall Score: {s['overall_score']}/100")
                    prompt_parts.append(f"  Volatilitas (ATR%): {s['volatility']}%")

        if new_context.get("news"):
            prompt_parts.append("\n\n=== BERITA TERKAIT ===")
            for news in new_context["news"]:
                prompt_parts.append(f"\n- {news['title']}")
                prompt_parts.append(f"  Sumber: {news['source']} | {news['date']}")

        return "\n".join(prompt_parts)

    def _build_conversation_messages(self) -> List[Dict]:
        messages = []
        for msg in self.conversation_history[-self.MAX_HISTORY :]:
            messages.append({"role": msg.role, "content": msg.content})
        return messages

    def _is_followup_question(self, question: str) -> bool:
        followup_indicators = [
            "kalau",
            "kalo",
            "gimana",
            "bagaimana kalo",
            "lebih bagus",
            "lebih baik",
            "kenapa",
            "mengapa",
            "bedanya",
            "perbandingan",
            "vs",
            "dibanding",
            "what about",
            "how about",
            "why",
            "compare",
            "versus",
            "which is better",
            "terus",
            "lalu",
            "kemudian",
            "ternyata",
            "oh",
            "jadi",
        ]
        question_lower = question.lower()
        return any(ind in question_lower for ind in followup_indicators)

    def run(self):
        if not self.ai.check_api_key():
            return

        self.console.print("\n" + "=" * 60)
        self.console.print("[bold cyan]AI ASSISTANT - Smart & Contextual[/bold cyan]")
        self.console.print("=" * 60)
        self.console.print("\n[dim]Fitur:[/dim]")
        self.console.print("  - Ingat percakapan sebelumnya (kontekstual)")
        self.console.print("  - Auto-fetch data saham yang disebutkan")
        self.console.print("  - Bisa tanya follow-up dan perbandingan")
        self.console.print("\n[dim]Contoh pertanyaan:[/dim]")
        self.console.print("  - Analisa BBCA untuk saya")
        self.console.print("  - Kalau BBRI gimana? (follow-up)")
        self.console.print("  - Mana yang lebih bagus, BBRI atau BMRI?")
        self.console.print("  - Ketik 'exit' untuk keluar\n")

        while True:
            try:
                self.console.print("[bold cyan]Tanya:[/bold cyan] ", end="")
                question = input().strip()

                if not question:
                    continue

                if question.lower() in ["exit", "quit", "q", "back", "keluar"]:
                    self.console.print("[yellow]Sampai jumpa![/yellow]")
                    break

                is_followup = self._is_followup_question(question)
                tickers = self._extract_tickers(question)

                new_context = {"stocks": []}

                if tickers:
                    self.console.print(
                        f"[dim]Fetching data for: {', '.join(tickers)}...[/dim]"
                    )
                    new_context = self._fetch_stock_context(tickers)

                    if new_context["stocks"]:
                        stock_info = []
                        for s in new_context["stocks"]:
                            change_pct = (
                                (
                                    (s["price"] - s["previous_close"])
                                    / s["previous_close"]
                                    * 100
                                )
                                if s["previous_close"] > 0
                                else 0
                            )
                            info = f"{s['ticker']}: {s['price']:,.0f} ({change_pct:+.2f}%), RSI={s.get('rsi', 'N/A')}, Trend={s.get('trend', 'N/A')}"
                            stock_info.append(info)
                        self.console.print(
                            f"[dim]Data loaded: {' | '.join(stock_info)}[/dim]"
                        )

                    if new_context.get("news"):
                        self.console.print(
                            f"[dim]Found {len(new_context['news'])} related news articles[/dim]"
                        )

                contextual_prompt = self._build_contextual_prompt(question, new_context)

                self.conversation_history.append(
                    ConversationMessage(
                        role="user", content=contextual_prompt, stock_context=tickers
                    )
                )

                messages = self._build_conversation_messages()

                system_prompt = self._get_smart_system_prompt()

                if is_followup and self.conversation_history:
                    prompt_set = self.prompt_manager.get_prompt_set()
                    if prompt_set.get("language") == "id":
                        system_prompt += "\n\nPENTING: Ini adalah pertanyaan lanjutan dari percakapan sebelumnya. Gunakan konteks sebelumnya untuk menjawab."
                    else:
                        system_prompt += "\n\nIMPORTANT: This is a follow-up question. Use previous context to answer."

                self.console.print("[dim]Thinking...[/dim]")
                response = self.ai.client.chat(
                    messages, system_prompt=system_prompt, max_tokens=2048
                )

                if response:
                    self.conversation_history.append(
                        ConversationMessage(role="assistant", content=response)
                    )
                    self.console.print("\n")
                    self.console.print(
                        Panel(
                            response,
                            title="[bold green]AI Response[/bold green]",
                            border_style="green",
                            padding=(1, 2),
                        )
                    )

                    if new_context.get("news"):
                        self.console.print(
                            "\n[bold cyan]Related News (Top 3):[/bold cyan]"
                        )
                        for n in new_context["news"][:3]:
                            title = (
                                n["title"][:60] + "..."
                                if len(n["title"]) > 60
                                else n["title"]
                            )
                            date_info = f"{n['date']} ({n.get('date_full', n['date'])})"
                            self.console.print(f"  * {title}")
                            self.console.print(
                                f"    [dim]{n['source']} | {date_info}[/dim]"
                            )

                self.console.print()

            except KeyboardInterrupt:
                self.console.print("\n[yellow]Sampai jumpa![/yellow]")
                break
            except Exception as e:
                self.console.print(f"[red]Error: {e}[/red]")

    def clear_history(self):
        self.conversation_history = []
        self.last_fetched_stocks = {}
        self.console.print("[dim]Conversation history cleared[/dim]")
