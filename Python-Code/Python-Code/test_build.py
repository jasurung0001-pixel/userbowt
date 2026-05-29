import asyncio
from database import init_db
from handlers.start import _build_main_text
import config

async def test():
    await init_db()
    
    # Try with owner ID
    try:
        text = await _build_main_text(config.OWNER_ID)
        print("Success for Owner:", text)
    except Exception as e:
        print("Error for Owner:", e)

if __name__ == '__main__':
    asyncio.run(test())
