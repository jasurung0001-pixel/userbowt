from aiogram import Router, F
from aiogram.types import CallbackQuery

from keyboards import stats_menu_kb, back_to_stats_kb
from database import get_total_stats, get_spread_history, get_group_count
from utils import send_clean

router = Router()


@router.callback_query(F.data == "stats_menu")
async def cb_stats_menu(callback: CallbackQuery):
    user_id = callback.from_user.id
    stats = await get_total_stats(user_id)
    count = await get_group_count(user_id)
    text = (
        f"<b>Statistik</b>\n\n"
        f"grup: {count}\n"
        f"total sebar: {stats[0]}x\n"
        f"berhasil: {stats[1]}\n"
        f"gagal: {stats[2]}"
    )
    await send_clean(callback, text, stats_menu_kb())
    await callback.answer()


@router.callback_query(F.data == "stats_dashboard")
async def cb_stats_dashboard(callback: CallbackQuery):
    user_id = callback.from_user.id
    stats = await get_total_stats(user_id)
    count = await get_group_count(user_id)
    total_sent = stats[1] + stats[2]
    rate = round(stats[1] / total_sent * 100, 1) if total_sent > 0 else 0

    text = (
        f"<b>Dashboard</b>\n\n"
        f"grup: {count}\n"
        f"session sebar: {stats[0]}\n"
        f"total kirim: {total_sent}\n"
        f"berhasil: {stats[1]}\n"
        f"gagal: {stats[2]}\n"
        f"success rate: {rate}%"
    )
    await send_clean(callback, text, back_to_stats_kb())
    await callback.answer()


@router.callback_query(F.data == "stats_history")
async def cb_stats_history(callback: CallbackQuery):
    user_id = callback.from_user.id
    history = await get_spread_history(user_id, 10)

    if not history:
        await send_clean(callback, "<b>Riwayat</b>\n\nBelum ada.", back_to_stats_kb())
        await callback.answer()
        return

    lines = []
    for i, h in enumerate(history, 1):
        status = {'completed': 'selesai', 'stopped': 'dihentikan', 'running': 'berjalan'}.get(h['status'], '?')
        time_str = h['started_at'][:16] if h['started_at'] else '-'
        preview = (h['message_preview'] or '-')[:25]
        lines.append(
            f"{i}. [{status}] {time_str}\n"
            f"   {preview}\n"
            f"   {h['success_count']}/{h['total_groups']}"
        )

    text = "<b>Riwayat</b>\n\n" + "\n\n".join(lines)
    await send_clean(callback, text, back_to_stats_kb())
    await callback.answer()
