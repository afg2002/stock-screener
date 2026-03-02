"""
📈 Stock Screener CLI - Indonesian Stocks
Beautiful CLI tool for screening uptrending stocks with volatility analysis
"""

import sys
from rich import print
from rich.theme import Theme
from rich.console import Console

# Custom Theme
CUSTOM_THEME = Theme(
    {
        "header": "bold cyan",
        "title": "bold magenta",
        "subtitle": "italic white",
        "success": "bold green",
        "warning": "bold yellow",
        "error": "bold red",
        "info": "cyan",
        "highlight": "bold yellow",
        "uptrend": "green",
        "downtrend": "red",
        "neutral": "white",
        "border": "cyan",
    }
)

console = Console(theme=CUSTOM_THEME)


def show_banner():
    """Display ASCII art banner"""
    banner = """
    +===============================================================+
    |                                                               |
    |       S T O C K   S C R E E N E R   C L I                     |
    |                                                               |
    |          [cyan]Indonesian Stock Screener CLI[/cyan]            |
    |          [cyan]Fast - Beautiful - Powerful[/cyan]              |
    |                                                               |
    +===============================================================+
    """
    print(banner)


def show_menu():
    """Display main menu"""
    from ui.menu import Menu

    menu = Menu()
    return menu.show_main_menu()


def main():
    """Main entry point"""
    try:
        # Show banner
        show_banner()

        # Show menu and get selection
        selection = show_menu()

        # Handle selection
        if selection == "quick_scan":
            from screens.quick_scan import QuickScan

            QuickScan().run()
        elif selection == "multi_screener":
            from screens.multi_screener import MultiScreener

            MultiScreener().run()
        elif selection == "stock_detail":
            from screens.stock_detail import StockDetail

            StockDetail().run()
        elif selection == "quick_quote":
            from screens.stock_detail import QuickQuote

            QuickQuote().run()
        elif selection == "advanced_scan":
            from screens.advanced_scan import AdvancedScan

            AdvancedScan().run()
        elif selection == "top_movers":
            from screens.top_movers import TopMovers

            TopMovers().run()
        elif selection == "ai_assistant":
            from screens.ai_analysis import AIAssistant

            AIAssistant().run()

        elif selection == "watchlist":
            from screens.watchlist import Watchlist

            Watchlist().run()

        elif selection == "portfolio":
            from screens.portfolio import PortfolioManager

            PortfolioManager().run()

        elif selection == "market_overview":
            from screens.market_overview import MarketOverview

            MarketOverview().run()
        elif selection == "settings":
            from screens.settings import Settings

            Settings().run()
        elif selection == "ticker_manager":
            from screens.ticker_manager import TickerManager

            TickerManager().run()
        elif selection == "idx_market":
            from screens.idx_market import IDXMarketData

            IDXMarketData().run()
        elif selection == "short_term":
            from screens.short_term import ShortTermScanner

            ShortTermScanner().run()
        elif selection == "exit":
            print(
                "\n[bold green]Thanks for using Stock Screener! Happy investing![/bold green]\n"
            )
            sys.exit(0)

        # Loop back to menu
        input("\n[dim]Press Enter to continue...[/dim]")
        main()

    except KeyboardInterrupt:
        print("\n\n[bold yellow]Goodbye! Happy investing![/bold yellow]\n")
        sys.exit(0)
    except Exception as e:
        print(f"\n[bold red]Error: {e}[/bold red]")
        sys.exit(1)


if __name__ == "__main__":
    main()
