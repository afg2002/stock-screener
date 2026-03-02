"""
Utilities - Common functions and helpers
"""

import os
import json
import csv
from datetime import datetime
from typing import List, Dict, Any, Optional
from rich import print
from rich.table import Table
from rich.panel import Panel
from questionary import select


def go_back(message: str = "Back") -> bool:
    """Standard back option for menus"""
    return True


def display_with_back_option(content: str, title: str = "Results") -> str:
    """Display content with back option"""
    print(Panel(content, title=f"[bold cyan]{title}[/bold cyan]", border_style="cyan"))
    return select("Options:", choices=["⬅️ Back"]).ask()


def export_to_csv(
    data: List[Dict], filename: str, directory: str = "./exports"
) -> bool:
    """Export data to CSV file"""
    try:
        os.makedirs(directory, exist_ok=True)
        filepath = os.path.join(directory, filename)

        if not data:
            print("[yellow]No data to export[/yellow]")
            return False

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)

        print(f"[green]Exported to {filepath}[/green]")
        return True
    except Exception as e:
        print(f"[red]Export failed: {e}[/red]")
        return False


def export_to_json(data: Any, filename: str, directory: str = "./exports") -> bool:
    """Export data to JSON file"""
    try:
        os.makedirs(directory, exist_ok=True)
        filepath = os.path.join(directory, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)

        print(f"[green]Exported to {filepath}[/green]")
        return True
    except Exception as e:
        print(f"[red]Export failed: {e}[/red]")
        return False


def format_number(num: float, decimal: int = 0) -> str:
    """Format number with thousand separator"""
    if num is None:
        return "N/A"
    return f"{num:,.{decimal}f}"


def format_currency(num: float, currency: str = "IDR") -> str:
    """Format as currency"""
    if num is None:
        return "N/A"
    return f"{currency} {num:,.0f}"


def format_percent(num: float) -> str:
    """Format as percentage"""
    if num is None:
        return "N/A"
    if num > 0:
        return f"+{num:.2f}%"
    return f"{num:.2f}%"


def format_volume(num: float) -> str:
    """Format volume in readable format"""
    if num is None:
        return "N/A"
    if num >= 1_000_000_000:
        return f"{num / 1_000_000_000:.2f}B"
    elif num >= 1_000_000:
        return f"{num / 1_000_000:.2f}M"
    elif num >= 1_000:
        return f"{num / 1_000:.2f}K"
    return str(num)


def create_results_table(
    title: str, headers: List[str], rows: List[List[str]]
) -> Table:
    """Create a formatted results table"""
    table = Table(
        title=f"[bold cyan]{title}[/bold cyan]",
        show_header=True,
        header_style="bold cyan",
        border_style="cyan",
        expand=True,
    )

    for header in headers:
        table.add_column(header)

    for row in rows:
        table.add_row(*row)

    return table


def confirm_action(message: str, default: bool = False) -> bool:
    """Ask for confirmation"""
    from questionary import confirm

    return confirm(message, default=default).ask()


def select_option(message: str, choices: List[str]) -> Optional[str]:
    """Select from options"""
    return select(message, choices=choices).ask()


def get_user_input(message: str, default: str = "") -> str:
    """Get user input"""
    from questionary import text

    result = text(message, default=default).ask()
    return result or ""


def save_preset(name: str, criteria: Dict, directory: str = "./presets") -> bool:
    """Save screener preset"""
    try:
        os.makedirs(directory, exist_ok=True)
        filepath = os.path.join(directory, f"{name}.json")

        preset = {
            "name": name,
            "created": datetime.now().isoformat(),
            "criteria": criteria,
        }

        with open(filepath, "w") as f:
            json.dump(preset, f, indent=2)

        print(f"[green]Preset '{name}' saved[/green]")
        return True
    except Exception as e:
        print(f"[red]Failed to save preset: {e}[/red]")
        return False


def load_preset(name: str, directory: str = "./presets") -> Optional[Dict]:
    """Load screener preset"""
    try:
        filepath = os.path.join(directory, f"{name}.json")

        with open(filepath, "r") as f:
            return json.load(f)
    except:
        return None


def list_presets(directory: str = "./presets") -> List[str]:
    """List available presets"""
    try:
        if not os.path.exists(directory):
            return []
        return [f[:-5] for f in os.listdir(directory) if f.endswith(".json")]
    except:
        return []


def display_menu_with_back(title: str, options: List[str]) -> Optional[str]:
    """Display menu with back option"""
    choices = options + ["⬅️ Back"]
    result = select(title, choices=choices).ask()

    if result == "⬅️ Back":
        return None
    return result
