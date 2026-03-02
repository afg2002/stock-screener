"""
IDX Data Provider - Fetch data from idxdata3.co.id
Provides: Stock Summary, Index Composition, Historical Data
"""

import os
import json
import requests
import zipfile
import io
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed


class IDXDataProvider:
    """Fetch data from IDX (idxdata3.co.id)"""

    BASE_URL = "https://idxdata3.co.id/Download_Data"
    CACHE_DIR = "./cache/idx"
    CACHE_DURATION = 3600  # 1 hour cache

    INDICES = {
        "LQ45": {
            "file": "LQ45",
            "name": "LQ45 Index",
            "description": "Top 45 liquid stocks",
        },
        "KOMPAS100": {
            "file": "KOMPAS100",
            "name": "Kompas 100",
            "description": "100 stocks by Kompas",
        },
        "IDX30": {
            "file": "IDX30",
            "name": "IDX 30",
            "description": "Top 30 blue chips",
        },
        "IDX80": {
            "file": "IDX80",
            "name": "IDX 80",
            "description": "Top 80 liquid stocks",
        },
        "JII": {
            "file": "JII",
            "name": "Jakarta Islamic Index",
            "description": "Sharia compliant stocks",
        },
        "JII70": {"file": "JII70", "name": "JII 70", "description": "70 sharia stocks"},
        "ISSI": {
            "file": "ISSI",
            "name": "Indonesia Sharia Stock Index",
            "description": "All sharia stocks",
        },
        "BISNIS": {
            "file": "BISNIS-27",
            "name": "Bisnis 27",
            "description": "27 business stocks",
        },
        "PEFINDO25": {
            "file": "PEFINDO25",
            "name": "Pefindo 25",
            "description": "25 investment grade bonds",
        },
        "IDXBUMN20": {
            "file": "IDXBUMN20",
            "name": "IDX BUMN 20",
            "description": "20 state-owned enterprises",
        },
        "IDXESGL": {
            "file": "IDXESGL",
            "name": "IDX ESG Leaders",
            "description": "ESG leaders",
        },
        "IDXG30": {
            "file": "IDXG30",
            "name": "IDX G30",
            "description": "30 growth stocks",
        },
        "IDXQ30": {
            "file": "IDXQ30",
            "name": "IDX Q30",
            "description": "30 quality stocks",
        },
        "IDXV30": {
            "file": "IDXV30",
            "name": "IDX V30",
            "description": "30 value stocks",
        },
        "INVESTOR33": {
            "file": "Investor33",
            "name": "Investor 33",
            "description": "33 investor picks",
        },
        "MNC36": {
            "file": "MNC36",
            "name": "MNC 36",
            "description": "36 MNC group stocks",
        },
        "SRIKEHATI": {
            "file": "SRI-KEHATI",
            "name": "SRI-KEHATI",
            "description": "Sustainable stocks",
        },
    }

    def __init__(self):
        os.makedirs(self.CACHE_DIR, exist_ok=True)

    def _get_headers(self) -> dict:
        return {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

    def _find_latest_file(self, folder: str, prefix: str) -> Optional[str]:
        """Find latest available file in folder"""
        headers = self._get_headers()

        today = datetime.now()
        for i in range(30):  # Try up to 30 days back
            d = today - timedelta(days=i)
            date_str = d.strftime("%y%m%d")

            if prefix == "SS":
                filename = f"SS{date_str}.zip"
            elif prefix == "BobotIndeks":
                filename = f"BobotIndeks{date_str}.zip"
            else:
                filename = f"{prefix}{date_str}.zip"

            url = f"{self.BASE_URL}/Daily/{folder}/{filename}"

            try:
                resp = requests.head(url, headers=headers, timeout=10)
                if resp.status_code == 200:
                    return url
            except:
                continue

        return None

    def _download_and_extract(self, url: str) -> Optional[bytes]:
        """Download and return file content"""
        try:
            resp = requests.get(url, headers=self._get_headers(), timeout=30)
            if resp.status_code == 200:
                return resp.content
        except:
            pass
        return None

    def get_stock_summary(self, date: Optional[str] = None) -> Optional[pd.DataFrame]:
        """Get daily stock summary from IDX

        Args:
            date: Date in YYMMDD format (e.g., "260220" for Feb 20, 2026)
        """
        if date:
            url = f"{self.BASE_URL}/Daily/Stock_Summary/SS{date}.zip"
        else:
            url = self._find_latest_file("Stock_Summary", "SS")

        if not url:
            print("[!] Could not find Stock Summary file")
            return None

        print(f"[*] Downloading Stock Summary from {url}")
        content = self._download_and_extract(url)

        if not content:
            return None

        try:
            with zipfile.ZipFile(io.BytesIO(content)) as z:
                dbf_file = [f for f in z.namelist() if f.endswith(".DBF")][0]
                z.extract(dbf_file, self.CACHE_DIR)

                from simpledbf import Dbf5

                dbf = Dbf5(os.path.join(self.CACHE_DIR, dbf_file))
                df = dbf.to_dataframe()

                # Filter regular stocks (4 letter codes)
                df = df[df["STK_CODE"].str.len() == 4]

                # Rename columns for clarity
                df = df.rename(
                    columns={
                        "STK_CODE": "ticker",
                        "STK_NAME": "name",
                        "STK_PREV": "prev_close",
                        "STK_HIGH": "high",
                        "STK_LOW": "low",
                        "STK_CLOS": "close",
                        "STK_VOLM": "volume",
                        "STK_AMNT": "value",
                        "STK_OPEN": "open",
                    }
                )

                # Calculate change
                df["change"] = df["close"] - df["prev_close"]
                df["change_pct"] = (df["change"] / df["prev_close"] * 100).round(2)

                # Add .JK suffix
                df["ticker"] = df["ticker"] + ".JK"

                print(f"[OK] Loaded {len(df)} stocks from IDX Stock Summary")
                return df[
                    [
                        "ticker",
                        "name",
                        "open",
                        "high",
                        "low",
                        "close",
                        "prev_close",
                        "change",
                        "change_pct",
                        "volume",
                        "value",
                    ]
                ]

        except Exception as e:
            print(f"[!] Error processing Stock Summary: {e}")
            return None

    def get_index_composition(self, index_name: str = "LQ45") -> Optional[pd.DataFrame]:
        """Get index composition from IDX

        Args:
            index_name: Index name (LQ45, KOMPAS100, IDX30, JII, etc.)
        """
        if index_name not in self.INDICES:
            print(f"[!] Unknown index: {index_name}")
            print(f"[i] Available: {', '.join(self.INDICES.keys())}")
            return None

        index_info = self.INDICES[index_name]
        file_prefix = index_info["file"]

        url = self._find_latest_file("Index_Weight", "BobotIndeks")

        if not url:
            print("[!] Could not find Index Weight file")
            return None

        print(f"[*] Downloading Index Weight from {url}")
        content = self._download_and_extract(url)

        if not content:
            return None

        try:
            with zipfile.ZipFile(io.BytesIO(content)) as z:
                # Find the correct file
                matching_files = [
                    f for f in z.namelist() if file_prefix in f and f.endswith(".xls")
                ]

                if not matching_files:
                    print(f"[!] Could not find {file_prefix} in archive")
                    return None

                xls_file = matching_files[0]
                z.extract(xls_file, self.CACHE_DIR)

                df = pd.read_excel(os.path.join(self.CACHE_DIR, xls_file), skiprows=2)

                # Set proper column names
                df.columns = [
                    "no",
                    "code",
                    "name",
                    "shares",
                    "last_price",
                    "market_cap",
                    "weight",
                ]

                # Clean up
                df = df.dropna(subset=["code"])
                df["code"] = df["code"].astype(str).str.strip()
                df["ticker"] = df["code"] + ".JK"
                df["weight"] = pd.to_numeric(df["weight"], errors="coerce")
                df["weight_pct"] = df["weight"].round(2)

                print(f"[OK] Loaded {len(df)} stocks from {index_info['name']}")
                return df[
                    [
                        "ticker",
                        "code",
                        "name",
                        "shares",
                        "last_price",
                        "market_cap",
                        "weight_pct",
                    ]
                ]

        except Exception as e:
            print(f"[!] Error processing Index Weight: {e}")
            return None

    def get_all_indices(self) -> Dict[str, pd.DataFrame]:
        """Get composition of all major indices"""
        results = {}

        for index_name in ["LQ45", "IDX30", "KOMPAS100"]:
            df = self.get_index_composition(index_name)
            if df is not None:
                results[index_name] = df

        return results

    def get_top_by_volume(self, limit: int = 20) -> Optional[pd.DataFrame]:
        """Get top stocks by trading volume"""
        df = self.get_stock_summary()
        if df is None:
            return None

        df = df.sort_values("volume", ascending=False)
        return df.head(limit)

    def get_top_by_value(self, limit: int = 20) -> Optional[pd.DataFrame]:
        """Get top stocks by trading value"""
        df = self.get_stock_summary()
        if df is None:
            return None

        df = df.sort_values("value", ascending=False)
        return df.head(limit)

    def get_gainers(self, limit: int = 20) -> Optional[pd.DataFrame]:
        """Get top gainers"""
        df = self.get_stock_summary()
        if df is None:
            return None

        df = df[df["change_pct"] > 0].sort_values("change_pct", ascending=False)
        return df.head(limit)

    def get_losers(self, limit: int = 20) -> Optional[pd.DataFrame]:
        """Get top losers"""
        df = self.get_stock_summary()
        if df is None:
            return None

        df = df[df["change_pct"] < 0].sort_values("change_pct", ascending=True)
        return df.head(limit)

    def get_stock_info_from_idx(self, ticker: str) -> Optional[dict]:
        """Get stock info from IDX data (faster than Yahoo Finance for Indonesian stocks)"""
        ticker_code = ticker.replace(".JK", "").upper()

        df = self.get_stock_summary()
        if df is None:
            return None

        match = df[df["ticker"] == ticker_code + ".JK"]
        if len(match) == 0:
            return None

        row = match.iloc[0]
        return {
            "ticker": row["ticker"],
            "name": row["name"],
            "price": row["close"],
            "prev_close": row["prev_close"],
            "open": row["open"],
            "high": row["high"],
            "low": row["low"],
            "change": row["change"],
            "change_pct": row["change_pct"],
            "volume": row["volume"],
            "value": row["value"],
        }

    def get_foreign_net_flow(self, ticker: str) -> Dict:
        """Get foreign net flow for a ticker
        Returns: {"flow": "net_buy" | "net_sell" | "neutral", "net_value": float}

        Note: IDX official API for foreign flow may require paid subscription.
        This method attempts multiple sources but may return neutral if unavailable.
        """
        ticker_code = ticker.replace(".JK", "").upper()

        # Try IDX API first
        try:
            from curl_cffi import requests as curl_requests

            headers = {
                "accept": "application/json, text/plain, */*",
                "Referer": "https://www.idx.co.id/",
            }

            url = f"https://www.idx.co.id/primary/MarketSummary/GetNetForeign/{ticker_code}"

            resp = curl_requests.get(
                url, headers=headers, impersonate="chrome", timeout=15
            )

            if resp.status_code == 200:
                data = resp.json()
                if data and len(data) > 0:
                    latest = data[0]
                    net_buy = latest.get("netBuy", 0)

                    if net_buy > 0:
                        return {"flow": "net_buy", "net_value": net_buy}
                    elif net_buy < 0:
                        return {"flow": "net_sell", "net_value": abs(net_buy)}

        except:
            pass

        # Try alternative: Estimate from volume anomaly
        # (This is a placeholder - actual implementation would need a paid data source)

        return {"flow": "neutral", "net_value": 0}

    def get_available_indices(self) -> Dict[str, dict]:
        """Get list of available indices"""
        return self.INDICES
