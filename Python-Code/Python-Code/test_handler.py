import asyncio
from unittest.mock import AsyncMock, MagicMock
from aiogram.types import Message, User, Chat
from aiogram.fsm.context import FSMContext
from handlers.start import cmd_start

async def test_start():
    user = User(id=5972208141, is_bot=False, first_name="Test")
    chat = Chat(id=5972208141, type="private")
    message = Message(message_id=1, date=123, chat=chat, text="/start", from_user=user)
    message.answer = AsyncMock()
    
    state = AsyncMock(spec=FSMContext)
    
    try:
        await cmd_start(message, state)
        print("MOCK CALL ARGS:", message.answer.call_args)
    except Exception as e:
        print("EXCEPTION IN START:", e)

if __name__ == '__main__':
    asyncio.run(test_start())
