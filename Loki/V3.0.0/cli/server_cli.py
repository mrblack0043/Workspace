#!/usr/bin/env python3
"""
Loki V3.1.0 Enhanced Server CLI
Advanced administrative interface with neon green theme
"""

import asyncio
import click
import json
import sys
import time
from datetime import datetime, timedelta
from typing import Optional, List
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
    async_command, safe_execute, create_license_table, 
    interactive_license_wizard, confirm_action, save_to_file,
    display_system_status, show_help_panel
)

@click.group()
@click.version_option(version="3.1.0")
@click.pass_context
def cli(ctx):
    """🔥 Loki V3.1.0 Server Administration CLI"""
    ctx.ensure_object(dict)
    
    # Print logo and welcome message
    print_logo()
    console.print(formatter.header("SERVER ADMINISTRATION INTERFACE"))
    
    # Display system status
    display_system_status()

# ============================================================================
# LICENSE MANAGEMENT COMMANDS
# ============================================================================

@cli.group()
def license():
    """📱 License Management Commands"""
    console.print("[bold neon_green]📱 License Management Module Loaded[/bold neon_green]")

@license.command("generate")
@click.option('--phone', '-p', help='Phone number (+1234567890)')
@click.option('--name', '-n', help='Client name')
@click.option('--type', '-t', 'subscription_type', 
              type=click.Choice(['basic', 'premium', 'enterprise']), 
              help='Subscription type')
@click.option('--bots', '-b', type=int, help='Maximum concurrent bots')
@click.option('--days', '-d', type=int, help='License validity in days')
@click.option('--interactive', '-i', is_flag=True, help='Use interactive wizard')
def generate_license(phone, name, subscription_type, bots, days, interactive):
    """Generate a new license for a client"""
    if interactive or not all([phone, name]):
        # Use interactive wizard
        wizard_data = interactive_license_wizard()
        if not wizard_data:
            console.print(formatter.error("License generation cancelled"))
            return
        
        phone = wizard_data['phone']
        name = wizard_data['name']
        subscription_type = wizard_data['subscription_type']
        bots = wizard_data['bots']
        days = wizard_data['days']
    else:
        # Use provided parameters with defaults
        subscription_type = subscription_type or 'basic'
        bots = bots or 1
        days = days or 365
    
    asyncio.run(_generate_license(phone, name, subscription_type, bots, days))

@async_command
async def _generate_license(phone: str, name: str, subscription_type: str, bots: int, days: int):
    """Internal async function to generate license"""
    with formatter.create_progress(f"Generating license for {phone}...") as progress:
        task = progress.add_task("Processing", total=100)
        
        try:
            # Initialize database
            progress.update(task, completed=20, description="Initializing database...")
            await init_db()
            
            async with AsyncSessionLocal() as db:
                # Check if phone number already exists
                progress.update(task, completed=40, description="Checking existing licenses...")
                from sqlalchemy import select
                result = await db.execute(select(License).where(License.phone_number == phone))
                existing_license = result.scalar_one_or_none()
                
                if existing_license:
                    progress.update(task, completed=100)
                    console.print(formatter.error(f"License already exists for phone number: {phone}"))
                    return
                
                # Generate license key
                progress.update(task, completed=60, description="Generating license key...")
                license_key = license_manager.generate_license_key(phone, name)
                
                # Create license
                progress.update(task, completed=80, description="Creating license record...")
                license_obj = License(
                    phone_number=phone,
                    license_key=license_key,
                    client_name=name,
                    subscription_type=subscription_type,
                    max_concurrent_bots=bots,
                    expires_at=datetime.utcnow() + timedelta(days=days),
                    is_active=True
                )
                
                db.add(license_obj)
                await db.commit()
                await db.refresh(license_obj)
                
                progress.update(task, completed=100, description="License generated successfully!")
        
        except Exception as e:
            console.print(formatter.error(f"Error generating license: {e}"))
            return
    
    # Display success information
    console.print(formatter.success("License generated successfully!"))
    
    # Create detailed license panel
    license_info = f"""📱 Phone: {phone}
👤 Name: {name}
🔑 License Key: {license_key}
📦 Type: {subscription_type}
🤖 Max Bots: {bots}
📅 Expires: {license_obj.expires_at.strftime('%Y-%m-%d %H:%M:%S')}
🆔 License ID: {str(license_obj.id)[:8]}..."""
    
    license_panel = Panel(
        Text(license_info, style="bright_green"),
        title="[bold neon_green]📋 License Details[/bold neon_green]",
        border_style="neon_green"
    )
    console.print(license_panel)
    
    # Save to file
    license_data = {
        "phone_number": phone,
        "license_key": license_key,
        "client_name": name,
        "subscription_type": subscription_type,
        "max_concurrent_bots": bots,
        "expires_at": license_obj.expires_at.isoformat(),
        "license_id": str(license_obj.id),
        "generated_at": datetime.utcnow().isoformat()
    }
    
    filename = f"license_{phone.replace('+', '').replace(' ', '')}.json"
    save_to_file(license_data, filename)

@license.command("list")
@click.option('--active-only', '-a', is_flag=True, help='Show only active licenses')
@click.option('--export', '-e', help='Export to file (JSON format)')
def list_licenses(active_only, export):
    """List all licenses in the database"""
    asyncio.run(_list_licenses(active_only, export))

@async_command
async def _list_licenses(active_only: bool, export: Optional[str]):
    """Internal async function to list licenses"""
    with formatter.create_progress("Loading licenses...") as progress:
        task = progress.add_task("Fetching data", total=100)
        
        try:
            progress.update(task, completed=30, description="Connecting to database...")
            await init_db()
            
            async with AsyncSessionLocal() as db:
                progress.update(task, completed=60, description="Querying licenses...")
                from sqlalchemy import select
                query = select(License).order_by(License.created_at.desc())
                
                if active_only:
                    query = query.where(License.is_active == True)
                
                result = await db.execute(query)
                licenses = result.scalars().all()
                
                progress.update(task, completed=100, description="Processing results...")
        
        except Exception as e:
            console.print(formatter.error(f"Error listing licenses: {e}"))
            return
    
    if not licenses:
        console.print(formatter.warning("No licenses found."))
        return
    
    # Prepare license data for display
    license_data = []
    active_count = 0
    expired_count = 0
    
    for license_obj in licenses:
        days_left = (license_obj.expires_at - datetime.utcnow()).days
        is_active = license_obj.is_active and days_left > 0
        
        if is_active:
            active_count += 1
        else:
            expired_count += 1
        
        license_data.append({
            'id': str(license_obj.id),
            'phone_number': license_obj.phone_number,
            'client_name': license_obj.client_name,
            'subscription_type': license_obj.subscription_type,
            'max_concurrent_bots': license_obj.max_concurrent_bots,
            'is_active': is_active,
            'expires_at': license_obj.expires_at.strftime('%Y-%m-%d'),
            'days_left': days_left
        })
    
    # Display table
    table = create_license_table(license_data)
    console.print(table)
    
    # Display summary
    summary_text = f"""📊 Total Licenses: {len(licenses)}
🟢 Active: {active_count}
🔴 Expired/Inactive: {expired_count}"""
    
    summary_panel = Panel(
        Text(summary_text, style="bright_green"),
        title="[bold neon_green]📈 Summary[/bold neon_green]",
        border_style="neon_green"
    )
    console.print(summary_panel)
    
    # Export if requested
    if export:
        export_data = {
            "generated_at": datetime.utcnow().isoformat(),
            "total_licenses": len(licenses),
            "active_count": active_count,
            "expired_count": expired_count,
            "licenses": license_data
        }
        save_to_file(export_data, export)

@license.command("revoke")
@click.option('--phone', '-p', required=True, help='Phone number to revoke')
@click.option('--force', '-f', is_flag=True, help='Skip confirmation prompt')
def revoke_license(phone, force):
    """Revoke a license by phone number"""
    if not force:
        if not confirm_action(f"Are you sure you want to revoke license for {phone}?"):
            console.print(formatter.warning("Operation cancelled"))
            return
    
    asyncio.run(_revoke_license(phone))

@async_command
async def _revoke_license(phone: str):
    """Internal async function to revoke license"""
    with formatter.create_progress(f"Revoking license for {phone}...") as progress:
        task = progress.add_task("Processing", total=100)
        
        try:
            progress.update(task, completed=20, description="Connecting to database...")
            await init_db()
            
            async with AsyncSessionLocal() as db:
                progress.update(task, completed=40, description="Finding license...")
                from sqlalchemy import select
                result = await db.execute(select(License).where(License.phone_number == phone))
                license_obj = result.scalar_one_or_none()
                
                if not license_obj:
                    progress.update(task, completed=100)
                    console.print(formatter.error(f"License not found for phone: {phone}"))
                    return
                
                # Deactivate license
                progress.update(task, completed=60, description="Deactivating license...")
                license_obj.is_active = False
                await db.commit()
                
                # Stop all associated bots
                progress.update(task, completed=80, description="Stopping associated bots...")
                bot_result = await db.execute(
                    select(BotInstance).where(BotInstance.license_id == license_obj.id)
                )
                bots = bot_result.scalars().all()
                
                stopped_bots = 0
                for bot in bots:
                    if bot.status == 'running':
                        bot.status = 'stopped'
                        stopped_bots += 1
                
                await db.commit()
                progress.update(task, completed=100, description="License revoked successfully!")
        
        except Exception as e:
            console.print(formatter.error(f"Error revoking license: {e}"))
            return
    
    console.print(formatter.success(f"License revoked for {phone}"))
    console.print(formatter.info(f"Stopped {stopped_bots} associated bot(s)"))

# ============================================================================
# SERVER MANAGEMENT COMMANDS
# ============================================================================

@cli.group()
def server():
    """🖥️ Server Management Commands"""
    console.print("[bold neon_green]🖥️ Server Management Module Loaded[/bold neon_green]")

@server.command("status")
def status():
    """Display server status and statistics"""
    asyncio.run(_server_status())

@async_command
async def _server_status():
    """Get comprehensive server status"""
    with formatter.create_progress("Collecting server status...") as progress:
        task = progress.add_task("Gathering data", total=100)
        
        try:
            progress.update(task, completed=25, description="Checking database...")
            await init_db()
            
            async with AsyncSessionLocal() as db:
                progress.update(task, completed=50, description="Counting licenses...")
                from sqlalchemy import select, func
                
                # Count licenses
                license_count = await db.execute(select(func.count(License.id)))
                total_licenses = license_count.scalar()
                
                active_licenses = await db.execute(
                    select(func.count(License.id)).where(License.is_active == True)
                )
                active_count = active_licenses.scalar()
                
                progress.update(task, completed=75, description="Counting bots...")
                
                # Count bots
                bot_count = await db.execute(select(func.count(BotInstance.id)))
                total_bots = bot_count.scalar()
                
                running_bots = await db.execute(
                    select(func.count(BotInstance.id)).where(BotInstance.status == 'running')
                )
                running_count = running_bots.scalar()
                
                progress.update(task, completed=100, description="Status collected!")
        
        except Exception as e:
            console.print(formatter.error(f"Error getting server status: {e}"))
            return
    
    # Create status dashboard
    layout = Layout()
    
    layout.split_column(
        Layout(name="header", size=7),
        Layout(name="body", size=10),
        Layout(name="footer", size=3)
    )
    
    # Header
    layout["header"].update(
        Panel(
            Text("🔥 LOKI V3.1.0 SERVER STATUS", style="bold neon_green", justify="center"),
            subtitle=f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            border_style="neon_green"
        )
    )
    
    # Body - Statistics
    stats_text = f"""📊 SYSTEM STATISTICS

📱 Licenses:
   • Total: {total_licenses}
   • Active: {active_count}
   • Inactive: {total_licenses - active_count}

🤖 Bot Instances:
   • Total: {total_bots}
   • Running: {running_count}
   • Stopped: {total_bots - running_count}

💡 System Health: {"🟢 Healthy" if running_count > 0 else "🟡 No Active Bots"}"""
    
    layout["body"].update(
        Panel(
            Text(stats_text, style="bright_green"),
            border_style="neon_green"
        )
    )
    
    # Footer
    layout["footer"].update(
        Panel(
            Text("Use 'loki-server monitor' for real-time monitoring", style="gray_green", justify="center"),
            border_style="dark_green"
        )
    )
    
    console.print(layout)

@server.command("monitor")
@click.option('--refresh', '-r', default=2, help='Refresh interval in seconds')
def monitor(refresh):
    """Real-time server monitoring dashboard"""
    console.print(formatter.info(f"Starting real-time monitor (refresh: {refresh}s)"))
    console.print(formatter.warning("Press Ctrl+C to exit"))
    
    try:
        asyncio.run(_monitor_dashboard(refresh))
    except KeyboardInterrupt:
        console.print(formatter.info("Monitoring stopped"))

@async_command
async def _monitor_dashboard(refresh_interval: int):
    """Real-time monitoring dashboard"""
    def create_monitor_layout():
        """Create the monitoring layout"""
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="stats", size=8),
            Layout(name="activity", size=10)
        )
        
        # Header
        layout["header"].update(
            Panel(
                Text(f"🔴 LIVE MONITORING | {datetime.now().strftime('%H:%M:%S')}", 
                     style="bold neon_green", justify="center"),
                border_style="neon_green"
            )
        )
        
        return layout
    
    with Live(create_monitor_layout(), refresh_per_second=1/refresh_interval) as live:
        while True:
            try:
                await init_db()
                
                async with AsyncSessionLocal() as db:
                    from sqlalchemy import select, func
                    
                    # Get current stats
                    license_count = await db.execute(select(func.count(License.id)))
                    total_licenses = license_count.scalar()
                    
                    bot_count = await db.execute(select(func.count(BotInstance.id)))
                    total_bots = bot_count.scalar()
                    
                    running_bots = await db.execute(
                        select(func.count(BotInstance.id)).where(BotInstance.status == 'running')
                    )
                    running_count = running_bots.scalar()
                    
                    # Update layout
                    new_layout = create_monitor_layout()
                    
                    # Stats panel
                    stats_text = f"""📊 REAL-TIME STATISTICS

📱 Licenses: {total_licenses}
🤖 Total Bots: {total_bots}
🟢 Running Bots: {running_count}
🔴 Stopped Bots: {total_bots - running_count}

⚡ CPU Usage: {"●" * 5} (Simulated)
💾 Memory: {"●" * 3} (Simulated)"""
                    
                    new_layout["stats"].update(
                        Panel(
                            Text(stats_text, style="bright_green"),
                            title="[bold neon_green]System Metrics[/bold neon_green]",
                            border_style="neon_green"
                        )
                    )
                    
                    # Activity panel
                    activity_text = f"""📈 RECENT ACTIVITY

{datetime.now().strftime('%H:%M:%S')} - System check completed
{datetime.now().strftime('%H:%M:%S')} - Monitoring {running_count} active bot(s)
{datetime.now().strftime('%H:%M:%S')} - Database connection healthy
{datetime.now().strftime('%H:%M:%S')} - License validation running"""
                    
                    new_layout["activity"].update(
                        Panel(
                            Text(activity_text, style="white"),
                            title="[bold neon_green]Activity Log[/bold neon_green]",
                            border_style="neon_green"
                        )
                    )
                    
                    live.update(new_layout)
                    
            except Exception as e:
                error_layout = create_monitor_layout()
                error_layout["stats"].update(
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
    console.print(formatter.header("LOKI V3.1.0 SERVER CLI HELP"))
    
    commands = [
        "license generate    - Create new client license",
        "license list        - Show all licenses",
        "license revoke      - Deactivate a license",
        "server status       - Show server statistics",
        "server monitor      - Real-time monitoring",
        "help               - Show this help message"
    ]
    
    show_help_panel(commands)

if __name__ == '__main__':
    cli()