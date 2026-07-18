"""
Loki V3.1.0 Neon Green Theme System
Advanced CLI styling and color management
"""
from rich.theme import Theme
from rich.style import Style
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from colorama import init, Fore, Back, Style as ColoramaStyle
import click

# Initialize colorama for Windows compatibility
init()

class NeonColors:
    """Neon green color palette for Loki CLI"""
    
    # Primary neon colors
    NEON_GREEN = "#00FF41"
    DARK_GREEN = "#00B82F"
    BRIGHT_GREEN = "#39FF6B"
    ELECTRIC_GREEN = "#00FF00"
    MATRIX_GREEN = "#00FF41"
    
    # Supporting colors
    GRAY_GREEN = "#4A6741"
    BLACK_BG = "#000000"
    WHITE_TEXT = "#FFFFFF"
    DARK_GRAY = "#333333"
    
    # Status colors
    SUCCESS = NEON_GREEN
    ERROR = "#FF0000"
    WARNING = "#FFFF00"
    INFO = BRIGHT_GREEN

class NeonTheme:
    """Rich console theme with neon green styling"""
    
    @classmethod
    def get_theme(cls):
        """Return Rich theme configuration"""
        return Theme({
            "neon_green": NeonColors.NEON_GREEN,
            "dark_green": NeonColors.DARK_GREEN,
            "bright_green": NeonColors.BRIGHT_GREEN,
            "electric_green": NeonColors.ELECTRIC_GREEN,
            "matrix_green": NeonColors.MATRIX_GREEN,
            "gray_green": NeonColors.GRAY_GREEN,
            "success": f"bold {NeonColors.SUCCESS}",
            "error": f"bold {NeonColors.ERROR}",
            "warning": f"bold {NeonColors.WARNING}",
            "info": f"bold {NeonColors.INFO}",
            "table.header": f"bold {NeonColors.NEON_GREEN}",
            "table.border": NeonColors.DARK_GREEN,
            "progress.bar": NeonColors.NEON_GREEN,
            "progress.completed": NeonColors.BRIGHT_GREEN,
            "panel.border": NeonColors.NEON_GREEN,
            "panel.title": f"bold {NeonColors.BRIGHT_GREEN}",
        })
    
    @classmethod
    def get_console(cls):
        """Return configured Rich console"""
        return Console(theme=cls.get_theme())

class NeonFormatter:
    """Formatting utilities for neon green theme"""
    
    def __init__(self):
        self.console = NeonTheme.get_console()
    
    def success(self, text: str) -> str:
        """Format success message"""
        return f"[bold {NeonColors.SUCCESS}]✅ {text}[/bold {NeonColors.SUCCESS}]"
    
    def error(self, text: str) -> str:
        """Format error message"""
        return f"[bold {NeonColors.ERROR}]❌ {text}[/bold {NeonColors.ERROR}]"
    
    def warning(self, text: str) -> str:
        """Format warning message"""
        return f"[bold {NeonColors.WARNING}]⚠️ {text}[/bold {NeonColors.WARNING}]"
    
    def info(self, text: str) -> str:
        """Format info message"""
        return f"[bold {NeonColors.INFO}]ℹ️ {text}[/bold {NeonColors.INFO}]"
    
    def header(self, text: str) -> Panel:
        """Create neon green header panel"""
        return Panel(
            Text(f"🔥 {text}", style="bold neon_green"),
            border_style="neon_green",
            padding=(1, 2)
        )
    
    def create_table(self, title: str) -> Table:
        """Create neon green styled table"""
        table = Table(
            title=f"[bold neon_green]{title}[/bold neon_green]",
            border_style="neon_green",
            header_style="bold neon_green"
        )
        return table
    
    def create_progress(self, description: str = "Processing...") -> Progress:
        """Create neon green progress bar"""
        return Progress(
            SpinnerColumn(spinner_style="neon_green"),
            TextColumn(f"[neon_green]{description}"),
            BarColumn(bar_width=None, style="neon_green", complete_style="bright_green"),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=self.console,
            expand=True
        )

class ClickTheme:
    """Click command styling for neon green theme"""
    
    @staticmethod
    def success(text: str):
        """Print success message"""
        click.echo(click.style(f"✅ {text}", fg='green', bold=True))
    
    @staticmethod
    def error(text: str):
        """Print error message"""
        click.echo(click.style(f"❌ {text}", fg='red', bold=True))
    
    @staticmethod
    def warning(text: str):
        """Print warning message"""
        click.echo(click.style(f"⚠️ {text}", fg='yellow', bold=True))
    
    @staticmethod
    def info(text: str):
        """Print info message"""
        click.echo(click.style(f"ℹ️ {text}", fg='cyan', bold=True))
    
    @staticmethod
    def header(text: str):
        """Print header with neon green styling"""
        click.echo(click.style(f"\n🔥 {text}", fg='green', bold=True))
        click.echo(click.style("=" * (len(text) + 3), fg='green'))

# Global console instance
console = NeonTheme.get_console()
formatter = NeonFormatter()
click_theme = ClickTheme()

# ASCII Art for Loki branding
LOKI_ASCII = """
╔╗ ╔╗╔══╗╔╗╔═╗╔══╗    ╔╗ ╔╗╔══╗ ╔═══╗ ╔═══╗
║║ ║║║╔╗║║║║╔╝╚╣╠╝    ║║ ║║╚╗╔╝ ║╔══╝ ║╔═╗║
║║ ║║║║║║║╚╝╝  ║║     ║║ ║║ ║║  ║╚══╗ ║║ ║║
║║ ║║║║║║║╔╗║  ║║     ║║ ║║ ║║  ╚══╗║ ║║ ║║
║╚═╝║║╚╝║║║║╚╗╔╣╠╗    ╚╗╔╝╔╝╚╗ ╔══╝║ ║╚═╝║
╚═══╝╚══╝╚╝╚═╝╚══╝     ╚╝ ╚══╝ ╚═══╝ ╚═══╝
"""

def print_logo():
    """Print Loki logo in neon green"""
    console.print(LOKI_ASCII, style="bold neon_green")
    console.print("Telegram Bot Management System V3.1.0", style="bright_green", justify="center")
    console.print("Enhanced CLI with Neon Green Theme", style="gray_green", justify="center")
    console.print()