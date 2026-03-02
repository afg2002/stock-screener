"""
Prompt Manager - Load and manage AI prompts from external files
"""

import os
import json
from typing import Dict, Optional, List
from pathlib import Path


class PromptManager:
    """Manage AI prompts from external JSON files"""

    DEFAULT_PROMPTS_DIR = "./prompts"
    USER_PROMPTS_DIR = "./user_prompts"
    SETTINGS_FILE = "./settings.json"

    def __init__(self, prompts_dir: str = None):
        self.prompts_dir = prompts_dir or self.DEFAULT_PROMPTS_DIR
        self._cache: Dict[str, dict] = {}

    def _load_prompt_file(self, filename: str) -> Optional[dict]:
        """Load prompt from JSON file"""
        # Try user prompts first (customizable)
        user_path = os.path.join(self.USER_PROMPTS_DIR, filename)
        if os.path.exists(user_path):
            try:
                with open(user_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

        # Fall back to default prompts
        default_path = os.path.join(self.prompts_dir, filename)
        if os.path.exists(default_path):
            try:
                with open(default_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

        return None

    def get_prompt_set(self, name: str = None) -> dict:
        """Get prompt set by name or from settings"""
        if name is None:
            name = self._get_active_prompt_set()

        if name in self._cache:
            return self._cache[name]

        # Try to load from file
        filename = f"{name}.json"
        prompts = self._load_prompt_file(filename)

        if prompts:
            self._cache[name] = prompts
            return prompts

        # Return default Indonesian if not found
        return self.get_prompt_set("default_indonesian")

    def _get_active_prompt_set(self) -> str:
        """Get active prompt set from settings"""
        if os.path.exists(self.SETTINGS_FILE):
            try:
                with open(self.SETTINGS_FILE, "r") as f:
                    settings = json.load(f)
                    return settings.get("prompt_set", "default_indonesian")
            except Exception:
                pass
        return "default_indonesian"

    def get_system_prompt(self, name: str = None) -> str:
        """Get system prompt"""
        prompts = self.get_prompt_set(name)
        return prompts.get("system_prompt", "")

    def get_stock_analysis_prompt(self, stock_data: dict, name: str = None) -> str:
        """Get formatted stock analysis prompt"""
        prompts = self.get_prompt_set(name)
        template = prompts.get("stock_analysis", "")

        return template.format(
            ticker=stock_data.get("ticker", ""),
            price=stock_data.get("price", 0),
            sma_20=stock_data.get("sma_20", 0),
            sma_50=stock_data.get("sma_50", 0),
            sma_200=stock_data.get("sma_200", 0),
            rsi=stock_data.get("rsi", 0),
            macd=stock_data.get("macd", 0),
            macd_signal=stock_data.get("macd_signal", 0),
            trend=stock_data.get("trend", "unknown"),
            trend_score=stock_data.get("trend_score", 0),
            overall_score=stock_data.get("overall_score", 0),
        )

    def get_watchlist_summary_prompt(
        self, stocks_data: str, count: int, name: str = None
    ) -> str:
        """Get formatted watchlist summary prompt"""
        prompts = self.get_prompt_set(name)
        template = prompts.get("watchlist_summary", "")

        return template.format(count=count, stocks_data=stocks_data)

    def get_comparison_prompt(self, stocks_data: str, name: str = None) -> str:
        """Get formatted comparison prompt"""
        prompts = self.get_prompt_set(name)
        template = prompts.get("comparison", "")

        return template.format(stocks_data=stocks_data)

    def get_market_outlook_prompt(self, name: str = None) -> str:
        """Get market outlook prompt"""
        prompts = self.get_prompt_set(name)
        return prompts.get("market_outlook", "Give market outlook")

    def get_quick_tip_prompt(self, name: str = None) -> str:
        """Get quick tip prompt"""
        prompts = self.get_prompt_set(name)
        return prompts.get("quick_tip", "Give a quick tip")

    def list_available_prompts(self) -> List[Dict]:
        """List all available prompt sets"""
        result = []

        # Check default prompts
        if os.path.exists(self.prompts_dir):
            for f in os.listdir(self.prompts_dir):
                if f.endswith(".json"):
                    filepath = os.path.join(self.prompts_dir, f)
                    try:
                        with open(filepath, "r", encoding="utf-8") as file:
                            data = json.load(file)
                            result.append(
                                {
                                    "id": f.replace(".json", ""),
                                    "name": data.get("name", f),
                                    "language": data.get("language", "unknown"),
                                    "source": "default",
                                }
                            )
                    except Exception:
                        pass

        # Check user prompts
        if os.path.exists(self.USER_PROMPTS_DIR):
            for f in os.listdir(self.USER_PROMPTS_DIR):
                if f.endswith(".json"):
                    filepath = os.path.join(self.USER_PROMPTS_DIR, f)
                    try:
                        with open(filepath, "r", encoding="utf-8") as file:
                            data = json.load(file)
                            result.append(
                                {
                                    "id": f.replace(".json", ""),
                                    "name": data.get("name", f),
                                    "language": data.get("language", "unknown"),
                                    "source": "custom",
                                }
                            )
                    except Exception:
                        pass

        return result

    def create_custom_prompt(self, name: str, prompts: dict) -> bool:
        """Create a custom prompt set"""
        os.makedirs(self.USER_PROMPTS_DIR, exist_ok=True)

        filename = f"{name}.json"
        filepath = os.path.join(self.USER_PROMPTS_DIR, filename)

        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(prompts, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False

    def delete_custom_prompt(self, name: str) -> bool:
        """Delete a custom prompt set"""
        filepath = os.path.join(self.USER_PROMPTS_DIR, f"{name}.json")

        if os.path.exists(filepath):
            try:
                os.remove(filepath)
                if name in self._cache:
                    del self._cache[name]
                return True
            except Exception:
                pass

        return False

    def set_active_prompt_set(self, name: str):
        """Set active prompt set in settings"""
        settings = {}

        if os.path.exists(self.SETTINGS_FILE):
            try:
                with open(self.SETTINGS_FILE, "r") as f:
                    settings = json.load(f)
            except Exception:
                pass

        settings["prompt_set"] = name

        with open(self.SETTINGS_FILE, "w") as f:
            json.dump(settings, f, indent=2)

        # Clear cache
        self._cache.clear()

    def get_prompt_content(self, name: str) -> Optional[dict]:
        """Get raw prompt content for editing"""
        # Try user prompts first
        user_path = os.path.join(self.USER_PROMPTS_DIR, f"{name}.json")
        if os.path.exists(user_path):
            try:
                with open(user_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

        # Try default prompts
        default_path = os.path.join(self.prompts_dir, f"{name}.json")
        if os.path.exists(default_path):
            try:
                with open(default_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

        return None

    def update_prompt_content(self, name: str, content: dict) -> bool:
        """Update prompt content"""
        return self.create_custom_prompt(name, content)
