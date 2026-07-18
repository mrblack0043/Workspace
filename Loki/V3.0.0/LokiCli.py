#!/usr/bin/env python3
"""
Loki V3.1.0 Enhanced Command Line Interface
License management and server administration tool with neon green theme
"""

import asyncio
import click
import json
import sys
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from tabulate import tabulate

# Enhanced CLI imports
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

# Import our modules
from config.database import AsyncSessionLocal, init_db
from models.database import License, BotInstance, ActivityLog
from utils.auth import license_manager, security_utils
from config.settings import settings

# Import enhanced CLI components
try:
    from cli.themes import console, formatter, click_theme, print_logo
    from cli.utils import async_command, create_license_table
    CLI_ENHANCED = True
except ImportError:
    CLI_ENHANCED = False
    # Fallback to original styling
    from click import echo, style
    
    def success(text: str):
        """Print success message in green"""
        echo(style(text, fg='green', bold=True))
    
    def error(text: str):
        """Print error message in red"""
        echo(style(text, fg='red', bold=True))
    
    def info(text: str):
        """Print info message in blue"""
        echo(style(text, fg='blue'))
    
    def warning(text: str):
        """Print warning message in yellow"""
        echo(style(text, fg='yellow'))

@click.group()
@click.version_option(version="3.1.0")
def cli():
    """Loki V3.1.0 Enhanced License Management CLI"""
    if CLI_ENHANCED:
        print_logo()
        console.print(formatter.header("LICENSE MANAGEMENT CLI - V3.1.0"))
        console.print(formatter.info("Enhanced with neon green theme and improved features"))
    else:
        echo(style("🔥 Loki V3.1.0 License Management CLI", fg='cyan', bold=True))
        echo(style("=" * 40, fg='cyan'))

@cli.command()
@click.option('--phone', '-p', required=True, help='Phone number with country code (+1234567890)')
@click.option('--name', '-n', required=True, help='Client name')
@click.option('--type', '-t', 'subscription_type', default='basic', 
              type=click.Choice(['basic', 'premium', 'enterprise']), 
              help='Subscription type')
@click.option('--bots', '-b', default=1, type=int, help='Maximum concurrent bots')
@click.option('--days', '-d', default=365, type=int, help='License validity in days')
def generate_license(phone: str, name: str, subscription_type: str, bots: int, days: int):
    """Generate a new license for a client"""
    asyncio.run(_generate_license(phone, name, subscription_type, bots, days))

async def _generate_license(phone: str, name: str, subscription_type: str, bots: int, days: int):
    """Internal async function to generate license"""
    try:
        # Initialize database
        await init_db()
        
        async with AsyncSessionLocal() as db:
            # Check if phone number already exists
            result = await db.execute(select(License).where(License.phone_number == phone))
            existing_license = result.scalar_one_or_none()
            
            if existing_license:
                error(f"License already exists for phone number: {phone}")
                return
            
            # Generate license key
            license_key = license_manager.generate_license_key(phone, name)
            
            # Create license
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
            
            success("✅ License generated successfully!")
            echo("")
            echo(style("License Details:", fg='cyan', bold=True))
            echo(f"📱 Phone: {phone}")
            echo(f"👤 Name: {name}")
            echo(f"🔑 License Key: {license_key}")
            echo(f"📦 Type: {subscription_type}")
            echo(f"🤖 Max Bots: {bots}")
            echo(f"📅 Expires: {license_obj.expires_at.strftime('%Y-%m-%d %H:%M:%S')}")
            echo(f"🆔 License ID: {license_obj.id}")
            
            # Save to file
            license_data = {
                "phone_number": phone,
                "license_key": license_key,
                "client_name": name,
                "subscription_type": subscription_type,
                "max_concurrent_bots": bots,
                "expires_at": license_obj.expires_at.isoformat(),
                "license_id": str(license_obj.id)
            }
            
            filename = f"license_{phone.replace('+', '')}.json"
            with open(filename, 'w') as f:
                json.dump(license_data, f, indent=2)
            
            info(f"💾 License data saved to: {filename}")
            
    except Exception as e:
        error(f"❌ Error generating license: {e}")

@cli.command()
def list_licenses():
    """List all licenses in the database"""
    asyncio.run(_list_licenses())

async def _list_licenses():
    """Internal async function to list licenses"""
    try:
        await init_db()
        
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(License).order_by(License.created_at.desc()))
            licenses = result.scalars().all()
            
            if not licenses:
                warning("No licenses found.")
                return
            
            # Prepare table data
            headers = ["ID", "Phone", "Name", "Type", "Max Bots", "Status", "Expires", "Days Left"]
            table_data = []
            
            for license_obj in licenses:
                days_left = security_utils.days_until_expiry(license_obj.expires_at)
                status = "✅ Active" if license_obj.is_active and days_left > 0 else "❌ Inactive"
                
                table_data.append([
                    str(license_obj.id)[:8] + "...",
                    license_obj.phone_number,
                    license_obj.client_name or "N/A",
                    license_obj.subscription_type,
                    license_obj.max_concurrent_bots,
                    status,
                    license_obj.expires_at.strftime('%Y-%m-%d'),
                    f"{days_left} days" if days_left > 0 else "Expired"
                ])
            
            echo(style("📋 License List", fg='cyan', bold=True))
            echo(tabulate(table_data, headers=headers, tablefmt='grid'))
            echo(f"\nTotal licenses: {len(licenses)}")
            
    except Exception as e:
        error(f"❌ Error listing licenses: {e}")

@cli.command()
@click.option('--phone', '-p', required=True, help='Phone number to revoke')
@click.confirmation_option(prompt='Are you sure you want to revoke this license?')
def revoke_license(phone: str):
    """Revoke a license by phone number"""
    asyncio.run(_revoke_license(phone))

async def _revoke_license(phone: str):
    """Internal async function to revoke license"""
    try:
        await init_db()
        
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(License).where(License.phone_number == phone))
            license_obj = result.scalar_one_or_none()
            
            if not license_obj:
                error(f"❌ License not found for phone: {phone}")
                return
            
            # Deactivate license
            license_obj.is_active = False
            await db.commit()
            
            # Stop all associated bots
            bot_result = await db.execute(
                select(BotInstance).where(BotInstance.license_id == license_obj.id)
            )
            bots = bot_result.scalars().all()
            
            for bot in bots:
                await db.execute(
                    update(BotInstance)
                    .where(BotInstance.id == bot.id)
                    .values(status='stopped')
                )
            
            await db.commit()
            
            success(f"✅ License revoked for {phone}")
            if bots:
                info(f"🤖 Stopped {len(bots)} associated bot instances")
            
    except Exception as e:
        error(f"❌ Error revoking license: {e}")

@cli.command()
@click.option('--phone', '-p', required=True, help='Phone number to extend')
@click.option('--days', '-d', required=True, type=int, help='Additional days to add')
def extend_license(phone: str, days: int):
    """Extend license expiration date"""
    asyncio.run(_extend_license(phone, days))

async def _extend_license(phone: str, days: int):
    """Internal async function to extend license"""
    try:
        await init_db()
        
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(License).where(License.phone_number == phone))
            license_obj = result.scalar_one_or_none()
            
            if not license_obj:
                error(f"❌ License not found for phone: {phone}")
                return
            
            old_expiry = license_obj.expires_at
            license_obj.expires_at = license_obj.expires_at + timedelta(days=days)
            license_obj.is_active = True  # Reactivate if extending
            
            await db.commit()
            
            success(f"✅ License extended for {phone}")
            info(f"📅 Old expiry: {old_expiry.strftime('%Y-%m-%d %H:%M:%S')}")
            info(f"📅 New expiry: {license_obj.expires_at.strftime('%Y-%m-%d %H:%M:%S')}")
            info(f"⏰ Added: {days} days")
            
    except Exception as e:
        error(f"❌ Error extending license: {e}")

@cli.command()
def list_bots():
    """List all bot instances"""
    asyncio.run(_list_bots())

async def _list_bots():
    """Internal async function to list bots"""
    try:
        await init_db()
        
        async with AsyncSessionLocal() as db:
            # Join with License to get phone numbers
            result = await db.execute(
                select(BotInstance, License)
                .join(License, BotInstance.license_id == License.id)
                .order_by(BotInstance.created_at.desc())
            )
            bot_data = result.all()
            
            if not bot_data:
                warning("No bot instances found.")
                return
            
            # Prepare table data
            headers = ["Bot ID", "Phone", "Status", "Token", "User ID", "Created", "Last Activity"]
            table_data = []
            
            for bot_instance, license_obj in bot_data:
                table_data.append([
                    str(bot_instance.id)[:8] + "...",
                    license_obj.phone_number,
                    bot_instance.status,
                    bot_instance.bot_token[:10] + "...",
                    bot_instance.user_id,
                    bot_instance.created_at.strftime('%Y-%m-%d'),
                    bot_instance.last_activity.strftime('%Y-%m-%d %H:%M') if bot_instance.last_activity else "Never"
                ])
            
            echo(style("🤖 Bot Instances", fg='cyan', bold=True))
            echo(tabulate(table_data, headers=headers, tablefmt='grid'))
            echo(f"\nTotal bot instances: {len(bot_data)}")
            
    except Exception as e:
        error(f"❌ Error listing bots: {e}")

@cli.command()
def server_status():
    """Show server status and statistics"""
    asyncio.run(_server_status())

async def _server_status():
    """Internal async function to show server status"""
    try:
        await init_db()
        
        async with AsyncSessionLocal() as db:
            # Count licenses
            license_result = await db.execute(select(License))
            total_licenses = len(license_result.scalars().all())
            
            active_license_result = await db.execute(
                select(License).where(License.is_active == True)
            )
            active_licenses = len(active_license_result.scalars().all())
            
            # Count bots
            bot_result = await db.execute(select(BotInstance))
            total_bots = len(bot_result.scalars().all())
            
            running_bot_result = await db.execute(
                select(BotInstance).where(BotInstance.status == 'running')
            )
            running_bots = len(running_bot_result.scalars().all())
            
            # Recent activity
            recent_logs = await db.execute(
                select(ActivityLog)
                .order_by(ActivityLog.timestamp.desc())
                .limit(5)
            )
            logs = recent_logs.scalars().all()
            
            echo(style("📊 Server Status", fg='cyan', bold=True))
            echo(style("=" * 40, fg='cyan'))
            echo(f"📱 Total Licenses: {total_licenses}")
            echo(f"✅ Active Licenses: {active_licenses}")
            echo(f"🤖 Total Bots: {total_bots}")
            echo(f"🟢 Running Bots: {running_bots}")
            echo(f"🕒 Server Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
            
            if logs:
                echo("\n" + style("Recent Activity:", fg='yellow', bold=True))
                for log in logs:
                    echo(f"  • {log.timestamp.strftime('%H:%M:%S')} - {log.event_type}: {log.message}")
            
    except Exception as e:
        error(f"❌ Error getting server status: {e}")

@cli.command()
def init_database():
    """Initialize the database with tables"""
    asyncio.run(_init_database())

async def _init_database():
    """Internal async function to initialize database"""
    try:
        info("🔧 Initializing database...")
        await init_db()
        success("✅ Database initialized successfully!")
        info("📊 Database tables created:")
        info("  • licenses")
        info("  • bot_instances")
        info("  • bot_sessions")
        info("  • activity_logs")
        
    except Exception as e:
        error(f"❌ Error initializing database: {e}")

if __name__ == '__main__':
    # Add required dependency check
    try:
        cli()
    except KeyboardInterrupt:
        echo("\n👋 Operation cancelled by user")
        sys.exit(0)
    except Exception as e:
        error(f"❌ Unexpected error: {e}")
        sys.exit(1)