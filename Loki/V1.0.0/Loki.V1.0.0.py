from telethon.sync import TelegramClient, events
from telethon import TelegramClient, connection
import os
api_id = 15442190
api_hash = "eb69c94027850b40964f7c0dba5bdcb0"
bot = TelegramClient('SecretBot', api_id, api_hash).start()
client = TelegramClient(
    'anon',
    api_id,
    api_hash,

)
@bot.on(events.NewMessage(pattern=r'(واسا دان بشه|واسا دان شه|بصبر دان بشه|بصبر دان شه|واسا|صبر|wait|waitaesc)', func=lambda e: e.is_reply))
async def show_image(event):
    userid = await bot.get_me()
    if event.sender_id == userid.id:
        try:
            message = await event.get_reply_message()
            download = await bot.download_media(message)
            await bot.send_message('me', file=download)
            os.remove(download)
        except Exception as e:
            await bot.send_message('me', f"خطایی دریافت شد:\n\n{e}")

bot.run_until_disconnected()