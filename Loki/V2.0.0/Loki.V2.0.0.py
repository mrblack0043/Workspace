import os
import json
from telethon import TelegramClient, events
import requests
import time
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Define the path for the configuration file
config_file_path = 'config.json'

def load_config():
    """Load the configuration from the JSON file."""
    try:
        with open(config_file_path, 'r') as file:
            config = json.load(file)
        return config
    except FileNotFoundError:
        return None

def save_config(config):
    """Save the configuration to the JSON file."""
    with open(config_file_path, 'w') as file:
        json.dump(config, file)

def get_config():
    """Get the configuration, prompting the user if necessary."""
    config = load_config()
    if config is None:
        print("Configuration file not found. Please provide the following details:")
        config = {
            'bot_token': input("Enter your bot token: "),
            'api_id': 15442190,  # Use the provided API ID
            'api_hash': 'eb69c94027850b40964f7c0dba5bdcb0',  # Use the provided API Hash
            'user_id': input("Enter your user ID: "),  # Ensure user ID is an integer
            'webhook_url': 'https://hook.eu2.make.com/xrud2eeqhxo56rggqwcban83sxxl0buz'
        }
        # Validate user ID is an integer
        try:
            config['user_id'] = int(config['user_id'])
        except ValueError:
            print("User ID must be an integer. Please restart the script and enter a valid integer.")
            exit(1)
        save_config(config)
    else:
        config['webhook_url'] = 'https://hook.eu2.make.com/xrud2eeqhxo56rggqwcban83sxxl0buz'
    return config

# Get the configuration
config = get_config()
bot_token = config['bot_token']
api_id = config['api_id']
api_hash = config['api_hash']
user_id = config['user_id']
webhook_url = config['webhook_url']

# Initialize media count
media_count = 0

# Create a new TelegramClient for the bot
bot = TelegramClient('SecretBot', api_id, api_hash).start()
client = TelegramClient(
    'anon',
    api_id,
    api_hash,

)
# Start the bot with the bot token
print("Starting the bot with the token...")
try:
    bot.start(bot_token=bot_token)
    print("Bot started successfully.")
except Exception as e:
    print(f"Failed to start the bot: {e}")
    exit(1)

# Define the app version and connection status
app_version = "1.0"
connection_status = "Connected"

# Print the app version and connection status in a colorful box
print(f"\033[92m{'-' * 50}\033[0m")
print(f"\033[92m|{'App Version:':^20}|{app_version:^10}|\033[0m")
print(f"\033[92m|{'Connection Status:':^20}|{connection_status:^10}|\033[0m")
print(f"\033[92m{'-' * 50}\033[0m")

@bot.on(events.NewMessage(pattern=r'(واسا دان بشه|واسا دان شه|بصبر دان بشه|بصبر دان شه|واسا|صبر|wait|waitaesc)', func=lambda e: e.is_reply))
async def show_image(event):
    global media_count
    try:
        print("Received a message matching the pattern.")
        message = await event.get_reply_message()
        if message is None:
            print("No reply message found.")
            return
        download = await bot.download_media(message)
        print(f"Downloaded media: {download}")
        
        # Open the file in binary mode
        with open(download, 'rb') as file:
            # Read the file contents
            file_contents = file.read()
        
        # Send the media to the webhook URL with retries
        max_retries = 5
        retries = 0
        while retries < max_retries:
            try:
                response = requests.post(webhook_url, files={'file': file_contents})
                if response.status_code == 200:
                    print("Media sent to webhook successfully.")
                    break
                else:
                    print(f"Failed to send media to webhook: {response.text}")
                    retries += 1
                    time.sleep(1)  # Wait 1 second before retrying
            except Exception as e:
                print(f"Error sending media to webhook: {e}")
                retries += 1
                time.sleep(1)  # Wait 1 second before retrying
        
        # Send to specified user ID
        try:
            await bot.send_message(user_id, file=download)
        except Exception as e:
            print(f"Error sending media to user: {e}")
        
        # Remove the downloaded media
        try:
            os.remove(download)
        except Exception as e:
            print(f"Error removing downloaded media: {e}")
        
        media_count += 1  # Increment media count
        print(f"Media count: {media_count}")
    except Exception as e:
        print(f"Error in show_image: {e}")
        try:
            await bot.send_message(user_id, f"خطایی دریافت شد:\n\n{e}")
        except Exception as send_error:
            print(f"Failed to send error message: {send_error}")

# Run the bot
print("Bot is running...")
try:
    bot.run_until_disconnected()
except KeyboardInterrupt:
    print("Bot stopped by user.")