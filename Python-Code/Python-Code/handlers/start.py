from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from keyboards import main_menu_kb, back_to_main_kb
from database import (
    get_account, get_group_count, get_total_stats, get_setlist,
    add_allowed_user, delete_allowed_user, get_allowed_users
)
from utils import send_clean
from config import OWNER_ID

router = Router()

from handlers.spread import get_spread_control

HELP_TEXT = (
    "<b>Cara Pakai</b>\n\n"
    "Login dulu, lalu tekan Setlist.\n\n"
    "Ada 2 pilihan:\n"
    "• <b>Forward</b> — masukkan link postingan channel, bot akan forward otomatis.\n"
    "• <b>Biasa</b> — kirim teks promosi, bisa pakai foto/video (maks 1 media). "
    "Langsung kirim, otomatis tersimpan.\n\n"
    "Lalu tekan Add Grup, pilih grup untuk sebar.\n\n"
    "Tekan Sebar. Bot akan langsung kirim 1x, "
    "lalu otomatis sebar ulang setiap interval yang ditentukan.\n\n"
    "Mau ganti setlist? Stop dulu, atur Setlist, lalu Sebar lagi.\n"
    "Mau hapus grup? Tekan Hapus Grup, pilih grupnya."
)


async def _build_main_text(user_id):
    account = await get_account(user_id)
    count = await get_group_count(user_id)
    setlist = await get_setlist(user_id)
    stats = await get_total_stats(user_id)

    acc_status = account['name'] or account['phone'] if account else "belum login"

    if setlist:
        if setlist['type'] == 'forward':
            sl = f"forward — {setlist['forward_link'][:35]}"
        else:
            preview = (setlist['text_content'] or setlist['caption'] or '')[:35]
            media = f" + {setlist['media_type']}" if setlist['media_type'] else ""
            sl = f"biasa{media} — {preview}"
    else:
        sl = "belum diset"

    ctrl = get_spread_control(user_id)
    sebar = "aktif" if ctrl['is_running'] else "tidak aktif"

    return (
        f"<b>JASEB</b>\n\n"
        f"akun: {acc_status}\n"
        f"setlist: {sl}\n"
        f"grup: {count}\n"
        f"sebar: {sebar}\n"
        f"total: {stats[1]} berhasil, {stats[2]} gagal"
    )

@router.message(Command("adduser"))
async def cmd_adduser(message: Message):
    if message.from_user.id != OWNER_ID:
        return
    try:
        args = message.text.split()
        if len(args) < 2:
            await message.answer("Format: /adduser <user_id>")
            return
        uid = int(args[1])
        await add_allowed_user(uid)
        await message.answer(f"✅ User ID {uid} berhasil ditambahkan.")
    except Exception as e:
        await message.answer(f"Error: {e}")

@router.message(Command("deluser"))
async def cmd_deluser(message: Message):
    if message.from_user.id != OWNER_ID:
        return
    try:
        args = message.text.split()
        if len(args) < 2:
            await message.answer("Format: /deluser <user_id>")
            return
        uid = int(args[1])
        await delete_allowed_user(uid)
        await message.answer(f"✅ User ID {uid} berhasil dihapus.")
    except Exception as e:
        await message.answer(f"Error: {e}")

@router.message(Command("users"))
async def cmd_users(message: Message):
    if message.from_user.id != OWNER_ID:
        return
    users = await get_allowed_users()
    if not users:
        await message.answer("Belum ada user yang diizinkan.")
        return
    text = "<b>Allowed Users:</b>\n" + "\n".join([f"• <code>{u}</code>" for u in users])
    await message.answer(text, parse_mode="HTML")

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    user_id = message.from_user.id
    await state.clear()
    text = await _build_main_text(user_id)
    ctrl = get_spread_control(user_id)
    kb = main_menu_kb(is_spreading=ctrl['is_running'])
    await message.answer(text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data == "main_menu")
async def cb_main_menu(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    await state.clear()
    text = await _build_main_text(user_id)
    ctrl = get_spread_control(user_id)
    kb = main_menu_kb(is_spreading=ctrl['is_running'])
    await send_clean(callback, text, kb)
    await callback.answer()


@router.callback_query(F.data == "help")
async def cb_help(callback: CallbackQuery):
    await send_clean(callback, HELP_TEXT, back_to_main_kb())
    await callback.answer()


@router.callback_query(F.data == "cancel")
async def cb_cancel(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    await state.clear()
    text = await _build_main_text(user_id)
    ctrl = get_spread_control(user_id)
    kb = main_menu_kb(is_spreading=ctrl['is_running'])
    await send_clean(callback, text, kb)
    await callback.answer()


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery):
    await callback.answer()
