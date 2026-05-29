import os
from dotenv import load_dotenv

load_dotenv()

# Bot Token (dari @BotFather)
BOT_TOKEN = os.getenv("BOT_TOKEN", "8622353344:AAECSVwCJFsK8trSBTzdX06ygVTOFthjQR4")

# Telegram API Credentials (dari https://my.telegram.org)
API_ID = int(os.getenv("API_ID", "32857640"))
API_HASH = os.getenv("API_HASH", "b004c7fee9ce0253dfd7f1b334c0828e")

# Owner ID (Telegram user ID yang boleh pakai bot)
OWNER_ID = int(os.getenv("OWNER_ID", "5972208141"))

# Database
DB_PATH = "data/jaseb.db"

# Default Settings
DEFAULT_SETTINGS = {
    "delay_min": "5",
    "delay_max": "15",
    "interval": "45",       # Interval sebar ulang (menit)
}
