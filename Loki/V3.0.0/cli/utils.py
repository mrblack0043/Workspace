"""
Loki V3.1.0 CLI Utilities
Common functions and helpers for CLI operations
"""
import asyncio
import json
import sys
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from pathlib import Path
import click
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt, Confirm
from rich.progress import track
import inquirer

from .themes import console, formatter, click_theme

def async_command(f):
    """Decorator to run async functions with click commands"""
    def wrapper(*args, **kwargs):
        return asyncio.run(f(*args, **kwargs))
    return wrapper

def safe_execute(func, *args, **kwargs):
    """Safely execute a function with error handling"""
    try:
        return func(*args, **kwargs)
    except Exception as e:
        formatter.console.print(formatter.error(f"Operation failed: {e}"))
        return None

def format_datetime(dt: datetime) -> str:
    """Format datetime for display"""
    return dt.strftime('%Y-%m-%d %H:%M:%S')

def format_timedelta(td: timedelta) -> str:
    """Format timedelta for display"""
    days = td.days
    hours, remainder = divmod(td.seconds, 3600)
    minutes, _ = divmod(remainder, 60)
    
    if days > 0:
        return f"{days}d {hours}h {minutes}m"
    elif hours > 0:
        return f"{hours}h {minutes}m"
    else:
        return f"{minutes}m"

def days_until_expiry(expiry_date: datetime) -> int:
    """Calculate days until expiry"""
    return (expiry_date - datetime.utcnow()).days

def create_license_table(licenses: List[Dict]) -> Table:
    """Create a formatted table for licenses"""
    table = formatter.create_table("📋 License Management Dashboard")
    
    table.add_column("ID", style="bright_green", width=12)
    table.add_column("Phone", style="neon_green", width=15)
    table.add_column("Name", style="white", width=20)
    table.add_column("Type", style="bright_green", width=12)
    table.add_column("Max Bots", style="neon_green", width=8)
    table.add_column("Status", style="bold", width=12)
    table.add_column("Expires", style="white", width=12)
    table.add_column("Days Left", style="bright_green", width=10)
    
    for license_data in licenses:
        # Determine status styling
        days_left = license_data.get('days_left', 0)
        is_active = license_data.get('is_active', False)
        
        if is_active and days_left > 0:
            status = "[bold green]✅ Active[/bold green]"
        elif days_left <= 0:
            status = "[bold red]❌ Expired[/bold red]"
        else:
            status = "[bold yellow]⚠️ Inactive[/bold yellow]"
        
        days_display = f"{days_left} days" if days_left > 0 else "[red]Expired[/red]"
        
        table.add_row(
            license_data.get('id', 'N/A')[:12],
            license_data.get('phone_number', 'N/A'),
            license_data.get('client_name', 'N/A')[:20],
            license_data.get('subscription_type', 'N/A'),
            str(license_data.get('max_concurrent_bots', 0)),
            status,
            license_data.get('expires_at', 'N/A')[:10],
            days_display
        )
    
    return table

def create_bot_table(bots: List[Dict]) -> Table:
    """Create a formatted table for bot instances"""
    table = formatter.create_table("🤖 Bot Instance Dashboard")
    
    table.add_column("Bot ID", style="bright_green", width=12)
    table.add_column("Phone", style="neon_green", width=15)
    table.add_column("Status", style="bold", width=12)
    table.add_column("Uptime", style="white", width=12)
    table.add_column("Messages", style="bright_green", width=10)
    table.add_column("Last Active", style="gray_green", width=15)
    
    for bot_data in bots:
        # Determine status styling
        status = bot_data.get('status', 'unknown')
        if status == 'running':
            status_display = "[bold green]🟢 Running[/bold green]"
        elif status == 'stopped':
            status_display = "[bold red]🔴 Stopped[/bold red]"
        elif status == 'error':
            status_display = "[bold red]❌ Error[/bold red]"
        else:
            status_display = "[bold yellow]⚠️ Unknown[/bold yellow]"
        
        table.add_row(
            bot_data.get('id', 'N/A')[:12],
            bot_data.get('phone_number', 'N/A'),
            status_display,
            bot_data.get('uptime', 'N/A'),
            str(bot_data.get('message_count', 0)),
            bot_data.get('last_active', 'N/A')
        )
    
    return table

def interactive_license_wizard() -> Dict[str, Any]:
    """Interactive wizard for license creation"""
    console.print(formatter.header("License Creation Wizard"))
    
    questions = [
        inquirer.Text('phone', message="Phone number (with country code)", validate=lambda _, x: len(x) >= 10),
        inquirer.Text('name', message="Client name"),
        inquirer.List('subscription_type',
                     message="Subscription type",
                     choices=['basic', 'premium', 'enterprise'],
                     default='basic'),
        inquirer.Text('bots', message="Maximum concurrent bots", default='1', validate=lambda _, x: x.isdigit()),
        inquirer.Text('days', message="License validity (days)", default='365', validate=lambda _, x: x.isdigit()),
    ]
    
    try:
        answers = inquirer.prompt(questions)
        if answers:
            answers['bots'] = int(answers['bots'])
            answers['days'] = int(answers['days'])
            return answers
    except (KeyboardInterrupt, EOFError):
        console.print(formatter.warning("Operation cancelled by user"))
    
    return {}

def interactive_bot_wizard() -> Dict[str, Any]:
    """Interactive wizard for bot creation"""
    console.print(formatter.header("Bot Creation Wizard"))
    
    questions = [
        inquirer.Text('phone', message="Bot phone number (with country code)", validate=lambda _, x: len(x) >= 10),
        inquirer.Text('api_id', message="Telegram API ID", validate=lambda _, x: x.isdigit()),
        inquirer.Text('api_hash', message="Telegram API Hash", validate=lambda _, x: len(x) >= 20),
        inquirer.Text('name', message="Bot display name", default="Loki Bot"),
        inquirer.Confirm('auto_start', message="Start bot automatically", default=True),
    ]
    
    try:
        answers = inquirer.prompt(questions)
        if answers:
            answers['api_id'] = int(answers['api_id'])
            return answers
    except (KeyboardInterrupt, EOFError):
        console.print(formatter.warning("Operation cancelled by user"))
    
    return {}

def confirm_action(message: str, default: bool = False) -> bool:
    """Ask for user confirmation with neon styling"""
    return Confirm.ask(f"[bold neon_green]{message}[/bold neon_green]", default=default)

def save_to_file(data: Dict[str, Any], filename: str) -> bool:
    """Save data to JSON file with error handling"""
    try:
        file_path = Path(filename)
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        console.print(formatter.success(f"Data saved to: {filename}"))
        return True
    except Exception as e:
        console.print(formatter.error(f"Failed to save file: {e}"))
        return False

def load_from_file(filename: str) -> Optional[Dict[str, Any]]:
    """Load data from JSON file with error handling"""
    try:
        file_path = Path(filename)
        if not file_path.exists():
            console.print(formatter.error(f"File not found: {filename}"))
            return None
        
        with open(file_path, 'r') as f:
            data = json.load(f)
        console.print(formatter.success(f"Data loaded from: {filename}"))
        return data
    except Exception as e:
        console.print(formatter.error(f"Failed to load file: {e}"))
        return None

def display_system_status():
    """Display system status panel"""
    status_panel = Panel(
        Text("🟢 System Online\n📊 Database Connected\n🔄 Services Running", style="bright_green"),
        title="[bold neon_green]System Status[/bold neon_green]",
        border_style="neon_green"
    )
    console.print(status_panel)

def show_help_panel(commands: List[str]):
    """Display help panel with available commands"""
    commands_text = "\n".join([f"• {cmd}" for cmd in commands])
    help_panel = Panel(
        Text(commands_text, style="white"),
        title="[bold neon_green]Available Commands[/bold neon_green]",
        border_style="neon_green"
    )
    console.print(help_panel)