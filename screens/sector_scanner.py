"""
Sector Scanner - Sector Rotation Analysis
Shows: Top performing sectors, sector heatmap, stocks within hot sectors
"""

import pandas as pd
import numpy as np
import sys
import io
from typing import Dict, List, Optional
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn


@dataclass
class SectorData:
    sector: str
    avg_change: float
    stock_count: int
    top_stocks: List[Dict]


class SectorScanner:
    """Scan and analyze sectors for rotation patterns"""

    SECTOR_MAP = {
        "Basic Materials": [
            "GOLD",
            "TINS",
            "ANTM",
            "INCO",
            "NICK",
            "TANG",
            "MDKA",
            "NICL",
            "PSAB",
            "CPRO",
        ],
        "Consumer Cyclical": [
            "ACES",
            "MAPI",
            "RALS",
            "LPPF",
            "UNVR",
            "HRMS",
            "WIKA",
            "PTPP",
            "PWON",
            "BSDE",
        ],
        "Consumer Defensive": [
            "ICBP",
            "INDF",
            "KLBF",
            "UNILEVER",
            "ROTI",
            "GOOD",
            "AQUA",
            "MSNY",
        ],
        "Energy": [
            "PERTAMINA",
            "MEDCO",
            "AKRA",
            "PGAS",
            "PTTEP",
            "ELSA",
            "CORE",
            "INDY",
        ],
        "Financials": [
            "BBCA",
            "BBRI",
            "BMRI",
            "BTPN",
            "BNI",
            "BDMN",
            "BBNI",
            "BSIM",
            "BTMS",
            "MAND",
        ],
        "Healthcare": [
            "KLIN",
            "HEAL",
            "SIL",
            "SILO",
            "MIRA",
            "PRDA",
            "VRNA",
            "KAEF",
            "INPC",
        ],
        "Industri": [
            "ASII",
            "UNTR",
            "ADHI",
            "WASKITA",
            "PTBA",
            "BRPT",
            "SMGR",
            "WOIC",
            "SSMS",
        ],
        "Real Estate": [
            "BSDE",
            "PWON",
            "LPKR",
            "SMRA",
            "CTRA",
            "DUTI",
            "DMAS",
            "PPRO",
            "FILM",
            "LAND",
        ],
        "Technology": ["BUKA", "GOTO", "BELI", "ENVY", "MTDL", "TSTR", "DICK", "SOTS"],
        "Telecommunications": ["TLKM", "EXCL", "ISAT", "FREN", "MORA", "BOLT"],
        "Utilities": ["PLNE", "PGAS", "PTTEP"],
    }

    def __init__(self):
        self.console = Console(force_terminal=True)

    def run(self):
        self.console.print("\n" + "=" * 60)
        self.console.print("[bold cyan]SECTOR ROTATION SCANNER[/bold cyan]")
        self.console.print("[dim]Deteksi sektor hot & rotation patterns[/dim]")
        self.console.print("=" * 60)

        action = self._select_action()

        if action == "sector_performance":
            self._show_sector_performance()
        elif action == "hot_sectors":
            self._show_hot_sectors()
        elif action == "stocks_in_sector":
            self._show_stocks_in_sector()

    def _select_action(self) -> str:
        from questionary import select

        choices = [
            "Sector Performance - Semua sektor comparison",
            "Hot Sectors - Sektor paling hot hari ini",
            "Stocks in Sector - Lihat saham per sektor",
            "Back to Main Menu",
        ]

        answer = select("Pilih:", choices=choices).ask()

        if "Performance" in answer:
            return "sector_performance"
        elif "Hot" in answer:
            return "hot_sectors"
        elif "Stocks" in answer:
            return "stocks_in_sector"
        else:
            return "back"

    def get_sector_performance(self) -> List[SectorData]:
        """Get performance of all sectors"""
        sector_changes = {}
        sector_stocks = {}

        tickers = self._get_all_tickers()

        def fetch_sector_data(ticker: str) -> Optional[Dict]:
            try:
                import yfinance as yf

                t = yf.Ticker(ticker)
                info = t.info

                sector = info.get("sector", "Unknown")
                if not sector:
                    return None

                hist = t.history(period="5d")
                if hist.empty:
                    return None

                change = (
                    (hist["Close"].iloc[-1] - hist["Close"].iloc[0])
                    / hist["Close"].iloc[0]
                    * 100
                )

                return {
                    "sector": sector,
                    "change": change,
                    "ticker": ticker,
                    "price": hist["Close"].iloc[-1],
                }
            except:
                return None

        with Progress(
            SpinnerColumn(style="cyan"),
            TextColumn("[bold cyan]Analyzing sectors...[/bold cyan]"),
            console=self.console,
        ) as progress:
            task = progress.add_task("Loading...", total=len(tickers))

            with ThreadPoolExecutor(max_workers=10) as executor:
                futures = {
                    executor.submit(fetch_sector_data, t): t for t in tickers[:200]
                }

                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        sector = result["sector"]
                        if sector not in sector_changes:
                            sector_changes[sector] = []
                            sector_stocks[sector] = []
                        sector_changes[sector].append(result["change"])
                        sector_stocks[sector].append(
                            {
                                "ticker": result["ticker"],
                                "change": result["change"],
                                "price": result["price"],
                            }
                        )
                    progress.update(task, advance=1)

        results = []
        for sector, changes in sector_changes.items():
            if changes:
                avg_change = np.mean(changes)
                top_stocks = sorted(
                    sector_stocks[sector], key=lambda x: x["change"], reverse=True
                )[:5]
                results.append(
                    SectorData(
                        sector=sector,
                        avg_change=avg_change,
                        stock_count=len(changes),
                        top_stocks=top_stocks,
                    )
                )

        results.sort(key=lambda x: x.avg_change, reverse=True)
        return results

    def _show_sector_performance(self):
        results = self.get_sector_performance()

        if not results:
            self.console.print("[yellow]No sector data available[/yellow]")
            return

        table = Table(
            title="Sector Performance", show_header=True, header_style="bold cyan"
        )
        table.add_column("Sector", style="bold")
        table.add_column("Avg Change %", justify="right")
        table.add_column("Stocks", justify="right")
        table.add_column("Top Stock", style="yellow")

        for s in results:
            top_ticker = (
                s.top_stocks[0]["ticker"].replace(".JK", "") if s.top_stocks else "-"
            )
            change_str = f"{s.avg_change:+.2f}%"
            color = "green" if s.avg_change > 0 else "red"

            table.add_row(
                s.sector[:25],
                f"[{color}]{change_str}[/{color}]",
                str(s.stock_count),
                top_ticker,
            )

        self.console.print(table)

    def _show_hot_sectors(self):
        results = self.get_sector_performance()

        if not results:
            return

        self.console.print("\n[bold cyan]🔥 HOT SECTORS TODAY[/bold cyan]\n")

        for i, s in enumerate(results[:5], 1):
            change_str = f"{s.avg_change:+.2f}%"
            color = "green" if s.avg_change > 0 else "red"

            self.console.print(f"[bold]{i}. {s.sector}[/bold]")
            self.console.print(
                f"   Change: [{color}]{change_str}[/{color}] | Stocks: {s.stock_count}"
            )

            if s.top_stocks[:3]:
                top_list = ", ".join(
                    [
                        f"{st['ticker'].replace('.JK', '')} ({st['change']:+.1f}%)"
                        for st in s.top_stocks[:3]
                    ]
                )
                self.console.print(f"   Top: {top_list}")
            self.console.print()

    def _show_stocks_in_sector(self):
        from questionary import select

        results = self.get_sector_performance()

        if not results:
            return

        sector_choices = [s.sector for s in results]
        sector_choices.sort()

        chosen = select("Pilih Sektor:", choices=sector_choices).ask()

        if not chosen:
            return

        sector_data = next((s for s in results if s.sector == chosen), None)

        if not sector_data:
            return

        table = Table(title=f"Stocks in {chosen}", show_header=True)
        table.add_column("Ticker", style="yellow")
        table.add_column("Price", justify="right")
        table.add_column("Change %", justify="right")

        for stock in sorted(
            sector_data.top_stocks, key=lambda x: x["change"], reverse=True
        ):
            change_str = f"{stock['change']:+.2f}%"
            color = "green" if stock["change"] > 0 else "red"

            table.add_row(
                stock["ticker"].replace(".JK", ""),
                f"{stock['price']:,.0f}",
                f"[{color}]{change_str}[/{color}]",
            )

        self.console.print(table)

    def _get_all_tickers(self) -> List[str]:
        from data.data_provider import DataProvider

        return DataProvider.get_all_indonesian_tickers()[:300]


def run_sector_scanner():
    scanner = SectorScanner()
    scanner.run()


if __name__ == "__main__":
    run_sector_scanner()
