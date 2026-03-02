"""
IDX Market Data - View data from idxdata3.co.id
Features: Stock Summary, Index Composition, Top Movers
"""

import os
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import print
from questionary import select
from typing import Optional


class IDXMarketData:
    """IDX Market Data viewer"""

    def __init__(self):
        self.console = Console()
        self.provider = None

    def _get_provider(self):
        if self.provider is None:
            from data.idx_data import IDXDataProvider

            self.provider = IDXDataProvider()
        return self.provider

    def run(self):
        self.console.print("\n" + "=" * 60)
        self.console.print("[bold cyan]IDX MARKET DATA[/bold cyan]")
        self.console.print("[dim]Data from idxdata3.co.id[/dim]")
        self.console.print("=" * 60)

        while True:
            choices = [
                "Market Summary (Gainers/Losers/Volume)",
                "Index Composition (LQ45, IDX30, KOMPAS100)",
                "View All Indices List",
                "Top by Trading Value",
                "Stock Lookup (from IDX data)",
                "Back to Main Menu",
            ]

            answer = select("Choose option:", choices=choices).ask()

            if not answer or "Back" in answer:
                return
            elif "Market Summary" in answer:
                self._show_market_summary()
            elif "Index Composition" in answer:
                self._show_index_composition()
            elif "View All Indices" in answer:
                self._show_indices_list()
            elif "Trading Value" in answer:
                self._show_top_value()
            elif "Stock Lookup" in answer:
                self._stock_lookup()

    def _show_market_summary(self):
        provider = self._get_provider()

        self.console.print("\n[dim]Fetching market data from IDX...[/dim]")

        gainers = provider.get_gainers(limit=10)
        losers = provider.get_losers(limit=10)
        top_volume = provider.get_top_by_volume(limit=10)

        if gainers is None:
            self.console.print("[red]Failed to fetch market data[/red]")
            return

        # Show gainers
        self.console.print("\n")
        self._show_table(
            gainers,
            "TOP GAINERS",
            "green",
            ["ticker", "name", "close", "change_pct", "volume"],
        )

        # Show losers
        self.console.print("\n")
        self._show_table(
            losers,
            "TOP LOSERS",
            "red",
            ["ticker", "name", "close", "change_pct", "volume"],
        )

        # Show top volume
        self.console.print("\n")
        self._show_table(
            top_volume,
            "TOP VOLUME",
            "cyan",
            ["ticker", "name", "close", "volume", "value"],
        )

    def _show_index_composition(self):
        provider = self._get_provider()

        indices = ["LQ45", "IDX30", "KOMPAS100", "JII", "IDX80"]

        self.console.print(
            "\n[dim]Available indices: LQ45, IDX30, KOMPAS100, JII, IDX80, etc.[/dim]"
        )

        from questionary import text

        index_name = text("Enter index name (default: LQ45):").ask()

        if not index_name:
            index_name = "LQ45"

        index_name = index_name.upper()

        self.console.print(f"\n[dim]Fetching {index_name} composition...[/dim]")

        df = provider.get_index_composition(index_name)

        if df is None:
            self.console.print(f"[red]Failed to fetch {index_name} data[/red]")
            return

        self.console.print(
            f"\n[bold cyan]{index_name} - {provider.INDICES.get(index_name, {}).get('name', '')}[/bold cyan]"
        )

        table = Table(show_header=True, header_style="bold cyan", border_style="cyan")
        table.add_column("No.", style="dim", width=4)
        table.add_column("Ticker", style="bold yellow")
        table.add_column("Name", style="white", max_width=30)
        table.add_column("Price", justify="right", style="green")
        table.add_column("Weight", justify="right", style="cyan")

        for i, row in df.head(30).iterrows():
            table.add_row(
                str(i + 1) if i < 30 else "...",
                row["ticker"],
                str(row["name"])[:30],
                f"{row['last_price']:,.0f}" if row["last_price"] else "N/A",
                f"{row['weight_pct']:.2f}%" if row["weight_pct"] else "N/A",
            )

        self.console.print(table)

        if len(df) > 30:
            self.console.print(f"[dim]... and {len(df) - 30} more stocks[/dim]")

    def _show_indices_list(self):
        provider = self._get_provider()

        indices = provider.get_available_indices()

        self.console.print("\n[bold cyan]AVAILABLE INDICES[/bold cyan]\n")

        table = Table(show_header=True, header_style="bold cyan", border_style="cyan")
        table.add_column("Index Code", style="bold yellow")
        table.add_column("Name", style="white")
        table.add_column("Description", style="dim")

        for code, info in indices.items():
            table.add_row(code, info["name"], info["description"])

        self.console.print(table)

    def _show_top_value(self):
        provider = self._get_provider()

        self.console.print("\n[dim]Fetching top stocks by trading value...[/dim]")

        df = provider.get_top_by_value(limit=25)

        if df is None:
            self.console.print("[red]Failed to fetch data[/red]")
            return

        self._show_table(
            df,
            "TOP BY TRADING VALUE",
            "cyan",
            ["ticker", "name", "close", "change_pct", "value"],
        )

    def _stock_lookup(self):
        from questionary import text

        ticker = text("Enter ticker (e.g., BBCA):").ask()

        if not ticker:
            return

        ticker = ticker.upper()
        if not ticker.endswith(".JK"):
            ticker = f"{ticker}.JK"

        provider = self._get_provider()

        self.console.print(f"\n[dim]Looking up {ticker}...[/dim]")

        info = provider.get_stock_info_from_idx(ticker)

        if info is None:
            self.console.print(f"[red]{ticker} not found in IDX data[/red]")
            return

        self.console.print(
            f"\n[bold cyan]{info['ticker']} - {info['name']}[/bold cyan]\n"
        )

        table = Table(show_header=False, border_style="cyan")
        table.add_column("Field", style="dim")
        table.add_column("Value", style="white")

        table.add_row("Price", f"{info['price']:,.0f} IDR")
        table.add_row("Previous Close", f"{info['prev_close']:,.0f}")
        table.add_row("Change", f"{info['change']:+,.0f} ({info['change_pct']:+.2f}%)")
        table.add_row("Day Range", f"{info['low']:,.0f} - {info['high']:,.0f}")
        table.add_row("Volume", f"{info['volume']:,.0f}")
        table.add_row("Value", f"IDR {info['value']:,.0f}")

        self.console.print(table)

    def _show_table(self, df, title: str, color: str, columns: list):
        """Helper to show a table"""
        table = Table(
            title=f"[bold {color}]{title}[/bold {color}]",
            show_header=True,
            header_style=f"bold {color}",
            border_style=color,
        )

        table.add_column("No.", style="dim", width=4)

        for col in columns:
            justify = (
                "right" if col in ["close", "change_pct", "volume", "value"] else "left"
            )
            style = (
                "green"
                if col == "close"
                else "bold yellow"
                if col == "ticker"
                else "white"
            )
            max_width = 25 if col == "name" else None

            table.add_column(
                col.upper().replace("_", " "),
                justify=justify,
                style=style,
                max_width=max_width,
            )

        for i, row in df.iterrows():
            values = [str(df.columns.get_loc(col) + 1) if col == "No." else ""]
            values = []

            for col in columns:
                val = row[col]
                if col == "change_pct":
                    if val > 0:
                        values.append(f"[green]+{val:.2f}%[/green]")
                    elif val < 0:
                        values.append(f"[red]{val:.2f}%[/red]")
                    else:
                        values.append("0.00%")
                elif col in ["close", "volume", "value"]:
                    values.append(f"{val:,.0f}")
                elif col == "name":
                    values.append(str(val)[:25])
                else:
                    values.append(str(val))

            table.add_row(str(len(table.rows) + 1), *values)

        self.console.print(table)
