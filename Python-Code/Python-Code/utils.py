"""Helper untuk delete pesan lama + kirim baru (biar chat bersih)."""
from aiogram.types import CallbackQuery, Message


async def send_clean(callback: CallbackQuery, text: str, reply_markup=None):
    """Hapus pesan lama, kirim pesan baru."""
    try:
        await callback.message.delete()
    except Exception:
        pass
    return await callback.message.answer(
        text, reply_markup=reply_markup, parse_mode="HTML"
    )
