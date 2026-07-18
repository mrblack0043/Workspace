#!/usr/bin/env python3
"""
Loki V3.1.0 Enhanced Client CLI
Bot management interface with neon green theme
"""

import asyncio
import click
import json
import sys
import time
import httpx
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from pathlib import Path

# Rich imports for enhanced CLI
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.progress import Progress, track
from rich.live import Live
from rich.layout import Layout
from rich.prompt import Prompt, Confirm

# Import our modules
try:
    from config.database import AsyncSessionLocal, init_db
    from models.database import License, BotInstance, ActivityLog
    from utils.auth import license_manager, security_utils
    from config.settings import settings
except ImportError as e:
    click.echo(f"❌ Import error: {e}")
    click.echo("Please ensure you're running from the correct directory and dependencies are installed.")
    sys.exit(1)

# Import CLI utilities
from .themes import console, formatter, click_theme, print_logo
from .utils import (
    async_command, safe_execute, create_bot_table, 
    interactive_bot_wizard, confirm_action, save_to_file,
    display_system_status, show_help_panel
)

# Global client configuration
CLIENT_CONFIG = {
    "server_url": "http://localhost:8000",
    "api_key": None,
    "phone_number": None
}

@click.group()
@click.version_option(version="3.1.0")
@click.pass_context
def cli(ctx):
    """🤖 Loki V3.1.0 Client Bot Management CLI"""
    ctx.ensure_object(dict)
    
    # Print logo and welcome message
    print_logo()
    console.print(formatter.header("BOT MANAGEMENT INTERFACE"))
    
    # Load client configuration
    load_client_config()

def load_client_config():
    """Load client configuration from file"""
    config_file = Path("client_config.json")
    if config_file.exists():
        try:
            with open(config_file, 'r') as f:
                loaded_config = json.load(f)
                CLIENT_CONFIG.update(loaded_config)
            console.print(formatter.success("Client configuration loaded"))
        except Exception as e:
            console.print(formatter.warning(f"Could not load config: {e}"))

def save_client_config():
    """Save client configuration to file"""
    try:
        with open("client_config.json", 'w') as f:
            json.dump(CLIENT_CONFIG, f, indent=2)
        console.print(formatter.success("Configuration saved"))
    except Exception as e:
        console.print(formatter.error(f"Could not save config: {e}"))

# ============================================================================
# AUTHENTICATION COMMANDS
# ============================================================================

@cli.group()
def auth():
    """🔐 Authentication Commands"""
    console.print("[bold neon_green]🔐 Authentication Module Loaded[/bold neon_green]")

@auth.command("login")
@click.option('--server', '-s', help='Server URL (default: http://localhost:8000)')
@click.option('--phone', '-p', help='Your phone number')
@click.option('--license-key', '-k', help='Your license key')
def login(server, phone, license_key):
    """Authenticate with Loki server"""
    # Update server URL if provided
    if server:
        CLIENT_CONFIG["server_url"] = server
    
    # Interactive input if not provided
    if not phone:
        phone = Prompt.ask("[bold neon_green]Enter your phone number[/bold neon_green]")
    
    if not license_key:
        license_key = Prompt.ask("[bold neon_green]Enter your license key[/bold neon_green]", password=True)
    
    asyncio.run(_authenticate(phone, license_key))

@async_command
async def _authenticate(phone: str, license_key: str):
    """Authenticate with the server"""
    with formatter.create_progress("Authenticating...") as progress:
        task = progress.add_task("Connecting", total=100)
        
        try:
            progress.update(task, completed=30, description="Connecting to server...")
            
            async with httpx.AsyncClient() as client:
                auth_data = {
                    "phone_number": phone,
                    "license_key": license_key
                }
                
                progress.update(task, completed=60, description="Validating credentials...")
                
                response = await client.post(
                    f"{CLIENT_CONFIG['server_url']}/api/auth/login",
                    json=auth_data,
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    auth_result = response.json()
                    CLIENT_CONFIG["api_key"] = auth_result.get("token")
                    CLIENT_CONFIG["phone_number"] = phone
                    
                    progress.update(task, completed=100, description="Authentication successful!")
                    
                    # Save configuration
                    save_client_config()
                    
                    console.print(formatter.success("Authentication successful!"))
                    
                    # Display user info
                    user_info = f"""👤 Phone: {phone}
🔑 License Status: Active
🤖 Max Bots: {auth_result.get('max_bots', 'Unknown')}
📅 License Expires: {auth_result.get('expires_at', 'Unknown')}"""
                    
                    info_panel = Panel(
                        Text(user_info, style="bright_green"),
                        title="[bold neon_green]👤 Account Information[/bold neon_green]",
                        border_style="neon_green"
                    )
                    console.print(info_panel)
                
                else:
                    progress.update(task, completed=100)
                    console.print(formatter.error(f"Authentication failed: {response.text}"))
        
        except httpx.TimeoutException:
            console.print(formatter.error("Connection timeout - check server URL"))
        except httpx.ConnectError:
            console.print(formatter.error("Could not connect to server"))
        except Exception as e:
            console.print(formatter.error(f"Authentication error: {e}"))

@auth.command("logout")
def logout():
    """Logout and clear stored credentials"""
    if confirm_action("Are you sure you want to logout?"):
        CLIENT_CONFIG["api_key"] = None
        CLIENT_CONFIG["phone_number"] = None
        save_client_config()
        console.print(formatter.success("Logged out successfully"))

@auth.command("status")
def auth_status():
    """Check authentication status"""
    if CLIENT_CONFIG.get("api_key"):
        console.print(formatter.success(f"Authenticated as: {CLIENT_CONFIG.get('phone_number')}"))
        console.print(formatter.info(f"Server: {CLIENT_CONFIG.get('server_url')}"))
    else:
        console.print(formatter.warning("Not authenticated - use 'auth login' first"))

# ============================================================================
# BOT MANAGEMENT COMMANDS
# ============================================================================

@cli.group()
def bot():
    """🤖 Bot Management Commands"""
    if not CLIENT_CONFIG.get("api_key"):
        console.print(formatter.warning("Please authenticate first using 'auth login'"))
        return
    
    console.print("[bold neon_green]🤖 Bot Management Module Loaded[/bold neon_green]")

@bot.command("create")
@click.option('--phone', '-p', help='Bot phone number')
@click.option('--api-id', '-i', help='Telegram API ID')
@click.option('--api-hash', '-h', help='Telegram API Hash')
@click.option('--name', '-n', help='Bot display name')
@click.option('--interactive', '-I', is_flag=True, help='Use interactive wizard')
def create_bot(phone, api_id, api_hash, name, interactive):
    """Create a new bot instance"""
    if not CLIENT_CONFIG.get("api_key"):
        console.print(formatter.error("Please authenticate first"))
        return
    
    if interactive or not all([phone, api_id, api_hash]):
        # Use interactive wizard
        wizard_data = interactive_bot_wizard()
        if not wizard_data:
            console.print(formatter.error("Bot creation cancelled"))
            return
        
        phone = wizard_data['phone']
        api_id = wizard_data['api_id']
        api_hash = wizard_data['api_hash']
        name = wizard_data.get('name', 'Loki Bot')
    else:
        name = name or 'Loki Bot'
    
    asyncio.run(_create_bot(phone, api_id, api_hash, name))

@async_command
async def _create_bot(phone: str, api_id: int, api_hash: str, name: str):
    """Create bot instance on server"""
    with formatter.create_progress(f"Creating bot {name}...") as progress:
        task = progress.add_task("Processing", total=100)
        
        try:
            progress.update(task, completed=20, description="Preparing bot data...")
            
            bot_data = {
                "phone_number": phone,
                "api_id": api_id,
                "api_hash": api_hash,
                "name": name
            }
            
            headers = {"Authorization": f"Bearer {CLIENT_CONFIG['api_key']}"}
            
            progress.update(task, completed=50, description="Sending request to server...")
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{CLIENT_CONFIG['server_url']}/api/bots/create",
                    json=bot_data,
                    headers=headers,
                    timeout=30.0
                )
                
                progress.update(task, completed=90, description="Processing response...")
                
                if response.status_code == 201:
                    bot_info = response.json()
                    progress.update(task, completed=100, description="Bot created successfully!")
                    
                    console.print(formatter.success(f"Bot '{name}' created successfully!"))
                    
                    # Display bot information
                    bot_details = f"""🤖 Bot Name: {name}
📱 Phone: {phone}
🆔 Bot ID: {bot_info.get('id', 'Unknown')}
📊 Status: {bot_info.get('status', 'Created')}
📅 Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
                    
                    bot_panel = Panel(
                        Text(bot_details, style="bright_green"),
                        title="[bold neon_green]🤖 Bot Details[/bold neon_green]",
                        border_style="neon_green"
                    )
                    console.print(bot_panel)
                
                else:
                    progress.update(task, completed=100)
                    console.print(formatter.error(f"Bot creation failed: {response.text}"))
        
        except Exception as e:
            console.print(formatter.error(f"Error creating bot: {e}"))

@bot.command("list")
@click.option('--running-only', '-r', is_flag=True, help='Show only running bots')
@click.option('--export', '-e', help='Export to file (JSON format)')
def list_bots(running_only, export):
    """List all your bot instances"""
    if not CLIENT_CONFIG.get("api_key"):
        console.print(formatter.error("Please authenticate first"))
        return
    
    asyncio.run(_list_bots(running_only, export))

@async_command
async def _list_bots(running_only: bool, export: Optional[str]):
    """List bot instances"""
    with formatter.create_progress("Loading bot list...") as progress:
        task = progress.add_task("Fetching data", total=100)
        
        try:
            progress.update(task, completed=30, description="Connecting to server...")
            
            headers = {"Authorization": f"Bearer {CLIENT_CONFIG['api_key']}"}
            params = {"running_only": running_only} if running_only else {}
            
            async with httpx.AsyncClient() as client:
                progress.update(task, completed=60, description="Fetching bot list...")
                
                response = await client.get(
                    f"{CLIENT_CONFIG['server_url']}/api/bots/list",
                    headers=headers,
                    params=params,
                    timeout=15.0
                )
                
                if response.status_code == 200:
                    bots_data = response.json()
                    progress.update(task, completed=100, description="Data loaded successfully!")
                else:
                    console.print(formatter.error(f"Failed to fetch bots: {response.text}"))
                    return
        
        except Exception as e:
            console.print(formatter.error(f"Error fetching bots: {e}"))
            return
    
    bots = bots_data.get('bots', [])
    
    if not bots:
        console.print(formatter.warning("No bot instances found."))
        console.print(formatter.info("Use 'bot create' to create your first bot"))
        return
    
    # Display bot table
    table = create_bot_table(bots)
    console.print(table)
    
    # Display summary
    running_count = len([b for b in bots if b.get('status') == 'running'])
    summary_text = f"""📊 Your Bot Summary:
🤖 Total Bots: {len(bots)}
🟢 Running: {running_count}
🔴 Stopped: {len(bots) - running_count}"""
    
    summary_panel = Panel(
        Text(summary_text, style="bright_green"),
        title="[bold neon_green]📈 Bot Statistics[/bold neon_green]",
        border_style="neon_green"
    )
    console.print(summary_panel)
    
    # Export if requested
    if export:
        export_data = {
            "generated_at": datetime.utcnow().isoformat(),
            "user": CLIENT_CONFIG.get('phone_number'),
            "total_bots": len(bots),
            "running_count": running_count,
            "bots": bots
        }
        save_to_file(export_data, export)

@bot.command("start")
@click.argument('bot_id')
@click.option('--wait', '-w', is_flag=True, help='Wait for startup confirmation')
def start_bot(bot_id, wait):
    """Start a bot instance"""
    if not CLIENT_CONFIG.get("api_key"):
        console.print(formatter.error("Please authenticate first"))
        return
    
    asyncio.run(_start_bot(bot_id, wait))

@async_command
async def _start_bot(bot_id: str, wait: bool):
    """Start bot instance"""
    with formatter.create_progress(f"Starting bot {bot_id}...") as progress:
        task = progress.add_task("Processing", total=100)
        
        try:
            headers = {"Authorization": f"Bearer {CLIENT_CONFIG['api_key']}"}
            
            progress.update(task, completed=30, description="Sending start command...")
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{CLIENT_CONFIG['server_url']}/api/bots/{bot_id}/start",
                    headers=headers,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    progress.update(task, completed=100, description="Start command sent!")
                    console.print(formatter.success(f"Bot {bot_id} start command sent"))
                    
                    if wait:
                        # Wait for confirmation
                        console.print(formatter.info("Waiting for startup confirmation..."))
                        await asyncio.sleep(5)  # Give time for startup
                        
                        # Check status
                        status_response = await client.get(
                            f"{CLIENT_CONFIG['server_url']}/api/bots/{bot_id}/status",
                            headers=headers
                        )
                        
                        if status_response.status_code == 200:
                            status_data = status_response.json()
                            if status_data.get('status') == 'running':
                                console.print(formatter.success("Bot is now running!"))
                            else:
                                console.print(formatter.warning(f"Bot status: {status_data.get('status')}"))
                
                else:
                    progress.update(task, completed=100)
                    console.print(formatter.error(f"Failed to start bot: {response.text}"))
        
        except Exception as e:
            console.print(formatter.error(f"Error starting bot: {e}"))

@bot.command("stop")
@click.argument('bot_id')
@click.option('--force', '-f', is_flag=True, help='Skip confirmation prompt')
def stop_bot(bot_id, force):
    """Stop a bot instance"""
    if not CLIENT_CONFIG.get("api_key"):
        console.print(formatter.error("Please authenticate first"))
        return
    
    if not force:
        if not confirm_action(f"Are you sure you want to stop bot {bot_id}?"):
            console.print(formatter.warning("Operation cancelled"))
            return
    
    asyncio.run(_stop_bot(bot_id))

@async_command
async def _stop_bot(bot_id: str):
    """Stop bot instance"""
    with formatter.create_progress(f"Stopping bot {bot_id}...") as progress:
        task = progress.add_task("Processing", total=100)
        
        try:
            headers = {"Authorization": f"Bearer {CLIENT_CONFIG['api_key']}"}
            
            progress.update(task, completed=50, description="Sending stop command...")
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{CLIENT_CONFIG['server_url']}/api/bots/{bot_id}/stop",
                    headers=headers,
                    timeout=20.0
                )
                
                if response.status_code == 200:
                    progress.update(task, completed=100, description="Bot stopped successfully!")
                    console.print(formatter.success(f"Bot {bot_id} stopped"))
                else:
                    progress.update(task, completed=100)
                    console.print(formatter.error(f"Failed to stop bot: {response.text}"))
        
        except Exception as e:
            console.print(formatter.error(f"Error stopping bot: {e}"))

@bot.command("logs")
@click.argument('bot_id')
@click.option('--lines', '-n', default=50, help='Number of log lines to show')
@click.option('--follow', '-f', is_flag=True, help='Follow log output (real-time)')
def bot_logs(bot_id, lines, follow):
    """View bot logs"""
    if not CLIENT_CONFIG.get("api_key"):
        console.print(formatter.error("Please authenticate first"))
        return
    
    if follow:
        console.print(formatter.info(f"Following logs for bot {bot_id} (Ctrl+C to exit)"))
        try:
            asyncio.run(_follow_logs(bot_id))
        except KeyboardInterrupt:
            console.print(formatter.info("Log following stopped"))
    else:
        asyncio.run(_get_logs(bot_id, lines))

@async_command
async def _get_logs(bot_id: str, lines: int):
    """Get bot logs"""
    try:
        headers = {"Authorization": f"Bearer {CLIENT_CONFIG['api_key']}"}
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{CLIENT_CONFIG['server_url']}/api/bots/{bot_id}/logs",
                headers=headers,
                params={"lines": lines},
                timeout=15.0
            )
            
            if response.status_code == 200:
                logs_data = response.json()
                logs = logs_data.get('logs', [])
                
                if logs:
                    console.print(formatter.header(f"Logs for Bot {bot_id} (last {lines} lines)"))
                    for log_entry in logs:
                        # Color code log levels
                        level = log_entry.get('level', 'INFO')
                        message = log_entry.get('message', '')
                        timestamp = log_entry.get('timestamp', '')
                        
                        if level == 'ERROR':
                            console.print(f"[red]{timestamp} [{level}] {message}[/red]")
                        elif level == 'WARNING':
                            console.print(f"[yellow]{timestamp} [{level}] {message}[/yellow]")
                        elif level == 'INFO':
                            console.print(f"[bright_green]{timestamp} [{level}] {message}[/bright_green]")
                        else:
                            console.print(f"[white]{timestamp} [{level}] {message}[/white]")
                else:
                    console.print(formatter.warning("No logs available"))
            else:
                console.print(formatter.error(f"Failed to get logs: {response.text}"))
    
    except Exception as e:
        console.print(formatter.error(f"Error getting logs: {e}"))

@async_command
async def _follow_logs(bot_id: str):
    """Follow bot logs in real-time"""
    headers = {"Authorization": f"Bearer {CLIENT_CONFIG['api_key']}"}
    
    while True:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{CLIENT_CONFIG['server_url']}/api/bots/{bot_id}/logs/stream",
                    headers=headers,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    # Process streaming logs
                    async for line in response.aiter_lines():
                        if line:
                            log_data = json.loads(line)
                            level = log_data.get('level', 'INFO')
                            message = log_data.get('message', '')
                            timestamp = log_data.get('timestamp', '')
                            
                            if level == 'ERROR':
                                console.print(f"[red]{timestamp} [{level}] {message}[/red]")
                            elif level == 'WARNING':
                                console.print(f"[yellow]{timestamp} [{level}] {message}[/yellow]")
                            else:
                                console.print(f"[bright_green]{timestamp} [{level}] {message}[/bright_green]")
                else:
                    console.print(formatter.error("Failed to connect to log stream"))
                    break
        
        except Exception as e:
            console.print(formatter.error(f"Log stream error: {e}"))
            await asyncio.sleep(5)  # Wait before retrying

# ============================================================================
# DASHBOARD COMMAND
# ============================================================================

@cli.command("dashboard")
@click.option('--refresh', '-r', default=3, help='Refresh interval in seconds')
def dashboard(refresh):
    """Interactive real-time dashboard"""
    if not CLIENT_CONFIG.get("api_key"):
        console.print(formatter.error("Please authenticate first"))
        return
    
    console.print(formatter.info(f"Starting dashboard (refresh: {refresh}s)"))
    console.print(formatter.warning("Press Ctrl+C to exit"))
    
    try:
        asyncio.run(_dashboard(refresh))
    except KeyboardInterrupt:
        console.print(formatter.info("Dashboard closed"))

@async_command
async def _dashboard(refresh_interval: int):
    """Real-time client dashboard"""
    def create_dashboard_layout():
        """Create the dashboard layout"""
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="user_info", size=6),
            Layout(name="bot_stats", size=8),
            Layout(name="recent_activity", size=8)
        )
        
        return layout
    
    with Live(create_dashboard_layout(), refresh_per_second=1/refresh_interval) as live:
        while True:
            try:
                headers = {"Authorization": f"Bearer {CLIENT_CONFIG['api_key']}"}
                
                async with httpx.AsyncClient() as client:
                    # Get user info and bot stats
                    user_response = await client.get(
                        f"{CLIENT_CONFIG['server_url']}/api/user/info",
                        headers=headers,
                        timeout=10.0
                    )
                    
                    bots_response = await client.get(
                        f"{CLIENT_CONFIG['server_url']}/api/bots/list",
                        headers=headers,
                        timeout=10.0
                    )
                    
                    if user_response.status_code == 200 and bots_response.status_code == 200:
                        user_data = user_response.json()
                        bots_data = bots_response.json()
                        
                        # Update layout
                        new_layout = create_dashboard_layout()
                        
                        # Header
                        new_layout["header"].update(
                            Panel(
                                Text(f"🤖 CLIENT DASHBOARD | {datetime.now().strftime('%H:%M:%S')}", 
                                     style="bold neon_green", justify="center"),
                                border_style="neon_green"
                            )
                        )
                        
                        # User info
                        user_text = f"""👤 User: {CLIENT_CONFIG.get('phone_number')}
📦 Plan: {user_data.get('subscription_type', 'Unknown')}
🤖 Max Bots: {user_data.get('max_bots', 'Unknown')}
📅 License Expires: {user_data.get('expires_at', 'Unknown')[:10]}
⏰ Days Remaining: {user_data.get('days_remaining', 'Unknown')}"""
                        
                        new_layout["user_info"].update(
                            Panel(
                                Text(user_text, style="bright_green"),
                                title="[bold neon_green]Account Information[/bold neon_green]",
                                border_style="neon_green"
                            )
                        )
                        
                        # Bot statistics
                        bots = bots_data.get('bots', [])
                        running_bots = len([b for b in bots if b.get('status') == 'running'])
                        total_messages = sum(b.get('message_count', 0) for b in bots)
                        
                        bot_stats_text = f"""🤖 Total Bots: {len(bots)}
🟢 Running: {running_bots}
🔴 Stopped: {len(bots) - running_bots}
📨 Total Messages: {total_messages}
⚡ Active Rate: {(running_bots/len(bots)*100):.1f}% """ if bots else "No bots configured"
                        
                        new_layout["bot_stats"].update(
                            Panel(
                                Text(bot_stats_text, style="bright_green"),
                                title="[bold neon_green]Bot Statistics[/bold neon_green]",
                                border_style="neon_green"
                            )
                        )
                        
                        # Recent activity
                        activity_text = f"""📈 RECENT ACTIVITY

{datetime.now().strftime('%H:%M:%S')} - Dashboard refresh completed
{datetime.now().strftime('%H:%M:%S')} - Monitoring {running_bots} active bot(s)
{datetime.now().strftime('%H:%M:%S')} - Total messages processed: {total_messages}
{datetime.now().strftime('%H:%M:%S')} - System status: {'🟢 Healthy' if running_bots > 0 else '🟡 No Active Bots'}"""
                        
                        new_layout["recent_activity"].update(
                            Panel(
                                Text(activity_text, style="white"),
                                title="[bold neon_green]Activity Monitor[/bold neon_green]",
                                border_style="neon_green"
                            )
                        )
                        
                        live.update(new_layout)
                    
                    else:
                        # Show error layout
                        error_layout = create_dashboard_layout()
                        error_layout["user_info"].update(
                            Panel(
                                Text("❌ Failed to connect to server", style="bold red"),
                                title="[bold red]Connection Error[/bold red]",
                                border_style="red"
                            )
                        )
                        live.update(error_layout)
            
            except Exception as e:
                error_layout = create_dashboard_layout()
                error_layout["user_info"].update(
                    Panel(
                        Text(f"❌ Error: {e}", style="bold red"),
                        title="[bold red]System Error[/bold red]",
                        border_style="red"
                    )
                )
                live.update(error_layout)
            
            await asyncio.sleep(refresh_interval)

# ============================================================================
# UTILITY COMMANDS
# ============================================================================

@cli.command("help")
def help_command():
    """Show detailed help information"""
    console.print(formatter.header("LOKI V3.1.0 CLIENT CLI HELP"))
    
    commands = [
        "auth login         - Authenticate with server",
        "auth logout        - Clear stored credentials",
        "auth status        - Check authentication status",
        "bot create         - Create new bot instance",
        "bot list           - Show your bot instances",
        "bot start <id>     - Start a bot",
        "bot stop <id>      - Stop a bot",
        "bot logs <id>      - View bot logs",
        "dashboard          - Real-time dashboard",
        "help              - Show this help message"
    ]
    
    show_help_panel(commands)

if __name__ == '__main__':
    cli()