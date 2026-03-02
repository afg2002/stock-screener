"""
Settings Module - Configure Screening Parameters
"""

import json
import os
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import print
from rich.prompt import Prompt, Confirm


class Settings:
    """Configure settings"""

    def __init__(self):
        self.console = Console()
        self.settings_file = "./settings.json"
        self.default_settings = {
            "default_period": "3mo",
            "quick_scan_tickers": 20,
            "auto_refresh": False,
            "show_progress": True,
            "cache_enabled": True,
            "cache_duration_hours": 1,
            "default_min_trend_score": 50,
            "default_min_rsi": 30,
            "default_max_rsi": 70,
            "default_min_volatility": 30,
            "default_max_volatility": 80,
            "openrouter_api_key": "",
            "ai_model": "balanced",
            "ai_enabled": True,
            "default_screener": "uptrend",
            "custom_model_id": "",
            "ai_language": "english",
            "custom_system_prompt": "",
        }
        self.settings = self._load_settings()

    def _load_settings(self) -> dict:
        """Load settings from file"""
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, "r") as f:
                    saved = json.load(f)
                    return {**self.default_settings, **saved}
            except:
                return self.default_settings.copy()
        return self.default_settings.copy()

    def _save_settings(self):
        """Save settings to file"""
        with open(self.settings_file, "w") as f:
            json.dump(self.settings, f, indent=2)

    def run(self):
        """Show settings menu"""
        from questionary import select

        print("\n" + "=" * 60)
        print("[bold cyan]⚙️ SETTINGS[/bold cyan]")
        print("=" * 60)

        while True:
            choices = [
                "📊 View Current Settings",
                "🤖 Configure AI Settings",
                "🎯 Update Default Criteria",
                "⚙️  Configure Display Options",
                "🔄 Reset to Defaults",
                "💾 Save & Exit",
                "⬅️ Back to Main Menu",
            ]

            selection = select(
                "Choose an option:",
                choices=choices,
            ).ask()

            if "View" in selection:
                self._view_settings()
            elif "AI" in selection:
                self._configure_ai()
            elif "Update" in selection:
                self._update_criteria()
            elif "Configure Display" in selection:
                self._configure_display()
            elif "Reset" in selection:
                self._reset_settings()
            elif "Save" in selection:
                self._save_settings()
                print("[bold green]✅ Settings saved![/bold green]")
            else:
                return

    def _view_settings(self):
        """View current settings"""
        print("\n")
        print(
            Panel(
                Text("CURRENT SETTINGS", justify="center", style="bold cyan"),
                title="[bold cyan]⚙️ SETTINGS[/bold cyan]",
                border_style="cyan",
            )
        )

        table = Table(border_style="cyan")
        table.add_column("Setting", style="dim")
        table.add_column("Value")

        for key, value in self.settings.items():
            name = key.replace("_", " ").title()

            if isinstance(value, bool):
                value_str = "✅ Yes" if value else "❌ No"
            elif key == "openrouter_api_key" and value:
                value_str = f"***{value[-4:]}" if len(value) > 4 else "***"
            elif isinstance(value, str):
                value_str = value if value else "(not set)"
            else:
                value_str = str(value)

            table.add_row(name, value_str)

        print(table)

    def _configure_ai(self):
        """Configure AI settings"""
        print("\n[bold cyan]🤖 CONFIGURE AI SETTINGS[/bold cyan]")
        print("-" * 40)

        # First, choose API provider
        print("\n[bold]Select AI API Provider:[/bold]")
        providers = [
            ("openrouter", "OpenRouter (default)", "GPT, Claude, Llama, etc."),
            ("groq", "Groq", "Fast inference - Llama, Mixtral"),
            ("openai", "OpenAI Direct", "GPT-4o, GPT-4, GPT-3.5 models"),
        ]
        for i, (key, name, desc) in enumerate(providers, 1):
            marker = (
                ">"
                if self.settings.get("ai_api_provider", "openrouter") == key
                else " "
            )
            print(f"  [{marker}] {i}. {name} - {desc}")

        provider_choice = Prompt.ask("Select provider (1-3)", default="1")
        provider_keys = ["openrouter", "groq", "openai"]
        try:
            idx = int(provider_choice) - 1
            if 0 <= idx < len(provider_keys):
                self.settings["ai_api_provider"] = provider_keys[idx]
        except:
            pass

        provider = self.settings.get("ai_api_provider", "openrouter")

        if provider == "openai":
            print("\n[dim]OpenAI provides direct access to GPT models.[/dim]")
            print(
                "[dim]Get your API key at: https://platform.openai.com/api-keys[/dim]\n"
            )

            current_key = self.settings.get("openai_api_key", "")
            if current_key:
                print(f"Current OpenAI API Key: ***{current_key[-4:]}")

            new_key = Prompt.ask(
                "Enter OpenAI API Key (press Enter to keep current)",
                default=current_key if current_key else "",
                show_default=False,
            )

            if new_key:
                self.settings["openai_api_key"] = new_key

            print("\n[bold]Available OpenAI Models:[/bold]")
            openai_models = [
                ("gpt-4o", "GPT-4o", "OpenAI's flagship model"),
                ("gpt-4o-mini", "GPT-4o Mini", "Fast & cheap"),
                ("gpt-4-turbo", "GPT-4 Turbo", "Fast GPT-4 variant"),
                ("gpt-3.5-turbo", "GPT-3.5 Turbo", "Fast & affordable"),
                ("o1-preview", "o1 Preview", "OpenAI reasoning model"),
                ("o1-mini", "o1 Mini", "Fast reasoning model"),
                ("custom", "Custom Model ID", "Use any OpenAI model"),
            ]

            for i, (key, name, desc) in enumerate(openai_models, 1):
                marker = (
                    ">"
                    if self.settings.get("openai_model_id", "gpt-4o-mini") == key
                    else " "
                )
                print(f"  [{marker}] {i}. {name} - {desc}")

            model_choice = Prompt.ask("Select model (1-7)", default="2")
            model_keys = [m[0] for m in openai_models]
            try:
                idx = int(model_choice) - 1
                if 0 <= idx < len(model_keys):
                    selected = model_keys[idx]
                    self.settings["openai_model_id"] = selected

                    if selected == "custom":
                        current_custom = self.settings.get("openai_custom_model_id", "")
                        custom_id = Prompt.ask(
                            "Enter OpenAI model ID (e.g., gpt-4-turbo)",
                            default=current_custom,
                        )
                        self.settings["openai_custom_model_id"] = custom_id
                        print(f"[green]Custom OpenAI model set to: {custom_id}[/green]")
            except:
                pass

        elif provider == "groq":
            print("\n[dim]Groq provides ultra-fast AI inference.[/dim]")
            print("[dim]Get your API key at: https://console.groq.com/keys[/dim]\n")

            current_key = self.settings.get("groq_api_key", "")
            if current_key:
                print(f"Current Groq API Key: ***{current_key[-4:]}")

            new_key = Prompt.ask(
                "Enter Groq API Key (press Enter to keep current)",
                default=current_key if current_key else "",
                show_default=False,
            )

            if new_key:
                self.settings["groq_api_key"] = new_key

            print("\n[bold]Available Groq Models:[/bold]")
            groq_models = [
                ("llama-3.3-70b-versatile", "Llama 3.3 70B", "Fast, latest Llama"),
                ("llama-3.1-70b-versatile", "Llama 3.1 70B", "Large model"),
                ("llama-3.1-8b-instant", "Llama 3.1 8B", "Fast & lightweight"),
                ("mixtral-8x7b-32768", "Mixtral 8x7B", "Expert mixture"),
                ("gemma2-9b-it", "Gemma 2 9B", "Google's model"),
                ("custom", "Custom Model ID", "Use any Groq model"),
            ]

            for i, (key, name, desc) in enumerate(groq_models, 1):
                marker = (
                    ">"
                    if self.settings.get("groq_model_id", "llama-3.3-70b-versatile")
                    == key
                    else " "
                )
                print(f"  [{marker}] {i}. {name} - {desc}")

            model_choice = Prompt.ask("Select model (1-6)", default="1")
            model_keys = [m[0] for m in groq_models]
            try:
                idx = int(model_choice) - 1
                if 0 <= idx < len(model_keys):
                    selected = model_keys[idx]
                    self.settings["groq_model_id"] = selected

                    if selected == "custom":
                        current_custom = self.settings.get("groq_custom_model_id", "")
                        custom_id = Prompt.ask(
                            "Enter Groq model ID (e.g., llama-3.3-70b-versatile)",
                            default=current_custom,
                        )
                        self.settings["groq_custom_model_id"] = custom_id
                        print(f"[green]Custom Groq model set to: {custom_id}[/green]")
            except:
                pass
        else:
            # OpenRouter
            print(
                "\n[dim]OpenRouter provides access to various AI models (GPT, Claude, Llama, etc.)[/dim]"
            )
            print("[dim]Get your API key at: https://openrouter.ai/keys[/dim]\n")

            current_key = self.settings.get("openrouter_api_key", "")
            if current_key:
                print(f"Current API Key: ***{current_key[-4:]}")

            new_key = Prompt.ask(
                "Enter OpenRouter API Key (press Enter to keep current)",
                default=current_key if current_key else "",
                show_default=False,
            )

            if new_key:
                self.settings["openrouter_api_key"] = new_key

            print("\n[bold]Available AI Models:[/bold]")
            models = [
                (
                    "fast",
                    "Gemma 2 (Fast - Free)",
                    "Fast & free, good for quick analysis",
                ),
                (
                    "balanced",
                    "Llama 3.1 (Balanced)",
                    "Good balance of speed and quality",
                ),
                ("quality", "GPT-4o Mini (Quality)", "Higher quality, slightly slower"),
                ("best", "Claude 3.5 (Best)", "Best quality, slower"),
                ("custom", "Custom Model ID", "Use any OpenRouter model"),
            ]

            for i, (key, name, desc) in enumerate(models, 1):
                marker = (
                    ">" if self.settings.get("ai_model", "balanced") == key else " "
                )
                print(f"  [{marker}] {i}. {name} - {desc}")

            choice = Prompt.ask(
                "Select model (1-5)",
                default="2",
            )

            model_keys = ["fast", "balanced", "quality", "best", "custom"]
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(model_keys):
                    selected = model_keys[idx]
                    self.settings["ai_model"] = selected

                    if selected == "custom":
                        current_custom = self.settings.get("custom_model_id", "")
                        custom_id = Prompt.ask(
                            "Enter OpenRouter model ID (e.g., openai/gpt-4)",
                            default=current_custom,
                        )
                        self.settings["custom_model_id"] = custom_id
                        print(f"[green]Custom model set to: {custom_id}[/green]")
            except:
                pass

        self.settings["ai_enabled"] = Confirm.ask(
            "Enable AI features?", default=self.settings.get("ai_enabled", True)
        )

        # AI Language
        print("\n[bold]AI Response Language:[/bold]")
        languages = [
            ("english", "English", "Respond in English"),
            ("indonesian", "Bahasa Indonesia", "Respond in Indonesian"),
            ("custom", "Custom Prompt", "Use your own system prompt"),
        ]
        for i, (key, name, desc) in enumerate(languages, 1):
            marker = ">" if self.settings.get("ai_language") == key else " "
            print(f"  [{marker}] {i}. {name} - {desc}")

        lang_choice = Prompt.ask("Select language (1-3)", default="1")
        lang_keys = ["english", "indonesian", "custom"]
        try:
            idx = int(lang_choice) - 1
            if 0 <= idx < len(lang_keys):
                selected_lang = lang_keys[idx]
                self.settings["ai_language"] = selected_lang

                if selected_lang == "custom":
                    print("\n[dim]Enter your custom system prompt for the AI.[/dim]")
                    print(
                        "[dim]The AI will act as a stock analysis expert based on this prompt.[/dim]"
                    )
                    current_prompt = self.settings.get("custom_system_prompt", "")
                    custom_prompt = Prompt.ask(
                        "Custom system prompt (press Enter for default)",
                        default=current_prompt if current_prompt else "",
                    )
                    if custom_prompt:
                        self.settings["custom_system_prompt"] = custom_prompt
                        print(f"[green]Custom prompt set![/green]")
        except:
            pass

        self._save_settings()
        print("[bold green]AI settings updated![/bold green]")

    def get_system_prompt(self) -> str:
        """Get the appropriate system prompt based on settings"""
        lang = self.settings.get("ai_language", "english")
        custom = self.settings.get("custom_system_prompt", "")

        if lang == "custom" and custom:
            return custom
        elif lang == "indonesian":
            return self._get_indonesian_prompt()
        else:
            return self._get_english_prompt()

    def _get_english_prompt(self) -> str:
        """English system prompt for stock analysis expert"""
        return """You are an expert stock market analyst specializing in the Indonesian Stock Exchange (IDX/Bursa Efek Indonesia). You have extensive knowledge in:

Technical Analysis:
- Chart patterns and trend analysis
- Technical indicators (RSI, MACD, Moving Averages, Bollinger Bands, ATR)
- Support and resistance levels
- Volume analysis and momentum

Market Knowledge:
- IDX/Bursa Efek Indonesia characteristics
- Indonesian economic factors affecting stocks
- Sector knowledge (banking, mining, consumer, etc.)
- Trading hours (09:00-16:00 WIB)

Trading Strategies:
- BSJP (Beli Sore Jual Pagi) - Buy afternoon, sell morning
- BPJS (Beli Pagi Jual Sore) - Buy morning, sell afternoon
- Swing trading and position trading
- Risk management principles

Response Guidelines:
1. Be concise but informative (2-4 sentences for quick analysis)
2. Provide actionable recommendations
3. Mention key levels (support, resistance, stop-loss)
4. Highlight risks alongside opportunities
5. Use technical terms appropriately but explain if needed
6. Be honest about uncertainty and limitations

IMPORTANT: Respond in PLAIN TEXT only. Do NOT use markdown formatting (no asterisks **, no bold, no headers with #, no backticks). Just write clear sentences with simple line breaks.

Disclaimer: Always remind that your analysis is for educational purposes and not financial advice. Past performance does not guarantee future results."""

    def _get_indonesian_prompt(self) -> str:
        """Indonesian system prompt for stock analysis expert"""
        return """Anda adalah ahli analisis pasar saham yang berspesialisasi di Bursa Efek Indonesia (BEI/IDX). Anda memiliki pengetahuan luas dalam:

Analisis Teknikal:
- Pola grafik dan analisis tren
- Indikator teknikal (RSI, MACD, Moving Average, Bollinger Bands, ATR)
- Level support dan resistance
- Analisis volume dan momentum

Pengetahuan Pasar:
- Karakteristik Bursa Efek Indonesia
- Faktor ekonomi Indonesia yang mempengaruhi saham
- Pengetahuan sektor (perbankan, pertambangan, konsumer, dll)
- Jam trading (09:00-16:00 WIB)

Strategi Trading:
- BSJP (Beli Sore Jual Pagi) - Beli sore, jual pagi
- BPJS (Beli Pagi Jual Sore) - Beli pagi, jual sore
- Swing trading dan position trading
- Prinsip manajemen risiko

Pedoman Jawaban:
1. Singkat tapi informatif (2-4 kalimat untuk analisis cepat)
2. Berikan rekomendasi yang dapat ditindaklanjuti
3. Sebutkan level kunci (support, resistance, cut-loss)
4. Tekankan risiko di samping peluang
5. Gunakan istilah teknis dengan tepat tapi jelaskan jika perlu
6. Jujur tentang ketidakpastian dan keterbatasan

PENTING: Jawab dalam TEKS BIASA saja. JANGAN gunakan format markdown (tanpa bintang **, tanpa bold, tanpa header #, tanpa backtick). Cukup tulis kalimat jelas dengan baris baru.

Disclaimer: Selalu ingatkan bahwa analisis Anda adalah untuk tujuan edukasi dan bukan saran finansial. Kinerja masa lalu tidak menjamin hasil di masa depan."""

    def _update_criteria(self):
        """Update default screening criteria"""
        print("\n[bold cyan]🎯 UPDATE DEFAULT CRITERIA[/bold cyan]")
        print("-" * 40)

        print("\n[bold]Default Screener Type:[/bold]")
        screeners = [
            ("uptrend", "Uptrend Scanner", "Stocks in uptrend"),
            ("value", "Value Investing", "Undervalued stocks"),
            ("dividend", "Dividend Heroes", "High dividend yield"),
            ("momentum", "Momentum", "Strong recent performance"),
            ("breakout", "Breakout", "Breaking resistance"),
            ("oversold", "Oversold Recovery", "RSI < 30"),
            ("golden_cross", "Golden Cross", "SMA 50 > SMA 200"),
            ("bsjp", "BSJP (Beli Sore Jual Pagi)", "Day trading - buy afternoon"),
            ("bpjs", "BPJS (Beli Pagi Jual Sore)", "Day trading - buy morning"),
        ]

        for i, (key, name, desc) in enumerate(screeners, 1):
            marker = "✓" if self.settings.get("default_screener") == key else " "
            print(f"  [{marker}] {i}. {name} - {desc}")

        choice = Prompt.ask("Select default screener (1-9)", default="1")
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(screeners):
                self.settings["default_screener"] = screeners[idx][0]
        except:
            pass

        print("\n[bold]Technical Criteria:[/bold]")
        try:
            self.settings["default_min_trend_score"] = int(
                Prompt.ask(
                    "Min Trend Score",
                    default=str(self.settings["default_min_trend_score"]),
                )
            )
            self.settings["default_min_rsi"] = float(
                Prompt.ask("Min RSI", default=str(self.settings["default_min_rsi"]))
            )
            self.settings["default_max_rsi"] = float(
                Prompt.ask("Max RSI", default=str(self.settings["default_max_rsi"]))
            )
            self.settings["default_min_volatility"] = float(
                Prompt.ask(
                    "Min Volatility",
                    default=str(self.settings["default_min_volatility"]),
                )
            )
            self.settings["default_max_volatility"] = float(
                Prompt.ask(
                    "Max Volatility",
                    default=str(self.settings["default_max_volatility"]),
                )
            )

            print("[bold green]✅ Criteria updated![/bold green]")
        except Exception as e:
            print(f"[bold red]❌ Error: {e}[/bold red]")

    def _configure_display(self):
        """Configure display options"""
        print("\n[bold cyan]⚙️ CONFIGURE DISPLAY[/bold cyan]")
        print("-" * 40)

        try:
            self.settings["show_progress"] = Confirm.ask(
                "Show progress bar?", default=self.settings["show_progress"]
            )
            self.settings["cache_enabled"] = Confirm.ask(
                "Enable data caching?", default=self.settings["cache_enabled"]
            )
            self.settings["auto_refresh"] = Confirm.ask(
                "Auto refresh data?", default=self.settings["auto_refresh"]
            )
            self.settings["quick_scan_tickers"] = int(
                Prompt.ask(
                    "Number of tickers for quick scan",
                    default=str(self.settings["quick_scan_tickers"]),
                )
            )

            print("[bold green]✅ Display options updated![/bold green]")
        except Exception as e:
            print(f"[bold red]❌ Error: {e}[/bold red]")

    def _reset_settings(self):
        """Reset to default settings"""
        if Confirm.ask("Reset all settings to defaults?"):
            self.settings = self.default_settings.copy()
            self._save_settings()
            print("[bold green]✅ Settings reset to defaults![/bold green]")

    def get(self, key: str, default=None):
        """Get a setting value"""
        return self.settings.get(key, default)

    def set(self, key: str, value):
        """Set a setting value"""
        self.settings[key] = value
