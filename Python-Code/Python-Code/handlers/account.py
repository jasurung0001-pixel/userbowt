from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import SessionPasswordNeededError, PhoneCodeInvalidError

from states import AccountStates
from keyboards import account_menu_kb, account_confirm_delete_kb, cancel_kb, back_to_main_kb
from database import get_account, save_account, delete_account
from config import API_ID, API_HASH
from utils import send_clean

router = Router()


@router.callback_query(F.data == "account_menu")
async def cb_account_menu(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    await state.clear()
    account = await get_account(user_id)
    if account:
        text = (
            f"<b>Akun Sebar</b>\n\n"
            f"nama: {account['name'] or '-'}\n"
            f"nomor: <code>{account['phone']}</code>\n"
            f"status: {'aktif' if account['status'] == 'active' else 'nonaktif'}"
        )
    else:
        text = "<b>Akun Sebar</b>\n\nBelum ada akun. Gunakan akun khusus, bukan akun utama."
    await send_clean(callback, text, account_menu_kb(bool(account)))
    await callback.answer()


@router.callback_query(F.data == "account_add")
async def cb_account_add(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    await state.set_state(AccountStates.waiting_phone)
    text = "<b>Tambah Akun</b>\n\nKirim nomor telepon.\nFormat: <code>+628xxxxxxxxxx</code>"
    await send_clean(callback, text, cancel_kb())
    await callback.answer()


@router.message(AccountStates.waiting_phone)
async def process_phone(message: Message, state: FSMContext):
    user_id = message.from_user.id
    phone = message.text.strip()
    if not phone.startswith("+"):
        phone = "+" + phone

    status_msg = await message.answer("Mengirim kode OTP...")

    try:
        client = TelegramClient(StringSession(), API_ID, API_HASH)
        await client.connect()
        result = await client.send_code_request(phone)
        session_string = client.session.save()

        await state.update_data(
            phone=phone,
            session_string=session_string,
            phone_code_hash=result.phone_code_hash
        )
        await state.set_state(AccountStates.waiting_code)
        await client.disconnect()

        try:
            await status_msg.delete()
        except Exception:
            pass
        await message.answer(
            "Kode OTP terkirim.\nMasukkan kode: <code>12345</code>",
            reply_markup=cancel_kb(), parse_mode="HTML"
        )
    except Exception as e:
        await state.clear()
        try:
            await status_msg.delete()
        except Exception:
            pass
        await message.answer(
            f"Gagal kirim OTP:\n<code>{str(e)[:200]}</code>",
            reply_markup=back_to_main_kb(), parse_mode="HTML"
        )


@router.message(AccountStates.waiting_code)
async def process_code(message: Message, state: FSMContext):
    user_id = message.from_user.id
    code = message.text.strip().replace(" ", "")
    data = await state.get_data()

    try:
        client = TelegramClient(StringSession(data['session_string']), API_ID, API_HASH)
        await client.connect()

        try:
            await client.sign_in(
                phone=data['phone'],
                code=code,
                phone_code_hash=data['phone_code_hash']
            )
        except SessionPasswordNeededError:
            session_string = client.session.save()
            await state.update_data(session_string=session_string)
            await state.set_state(AccountStates.waiting_password)
            await client.disconnect()
            await message.answer(
                "Akun punya 2FA.\nMasukkan password:",
                reply_markup=cancel_kb(), parse_mode="HTML"
            )
            return

        me = await client.get_me()
        session_string = client.session.save()
        name = f"{me.first_name or ''} {me.last_name or ''}".strip()

        await save_account(user_id, data['phone'], session_string, name)
        await client.disconnect()
        await state.clear()

        await message.answer(
            f"Akun ditambahkan.\n\nnama: {name}\nnomor: <code>{data['phone']}</code>",
            reply_markup=back_to_main_kb(), parse_mode="HTML"
        )
    except PhoneCodeInvalidError:
        try:
            await client.disconnect()
        except Exception:
            pass
        await message.answer("Kode salah, coba lagi:", reply_markup=cancel_kb(), parse_mode="HTML")
    except Exception as e:
        try:
            await client.disconnect()
        except Exception:
            pass
        await state.clear()
        await message.answer(
            f"Gagal login:\n<code>{str(e)[:200]}</code>",
            reply_markup=back_to_main_kb(), parse_mode="HTML"
        )


@router.message(AccountStates.waiting_password)
async def process_password(message: Message, state: FSMContext):
    user_id = message.from_user.id
    password = message.text.strip()
    data = await state.get_data()

    try:
        client = TelegramClient(StringSession(data['session_string']), API_ID, API_HASH)
        await client.connect()
        await client.sign_in(password=password)

        me = await client.get_me()
        session_string = client.session.save()
        name = f"{me.first_name or ''} {me.last_name or ''}".strip()

        await save_account(user_id, data['phone'], session_string, name)
        await client.disconnect()
        await state.clear()

        await message.answer(
            f"Akun ditambahkan.\n\nnama: {name}\nnomor: <code>{data['phone']}</code>",
            reply_markup=back_to_main_kb(), parse_mode="HTML"
        )
    except Exception as e:
        try:
            await client.disconnect()
        except Exception:
            pass
        await state.clear()
        await message.answer(
            f"Gagal login:\n<code>{str(e)[:200]}</code>",
            reply_markup=back_to_main_kb(), parse_mode="HTML"
        )


@router.callback_query(F.data == "account_status")
async def cb_account_status(callback: CallbackQuery):
    user_id = callback.from_user.id
    account = await get_account(user_id)
    if not account:
        await callback.answer("Tidak ada akun", show_alert=True)
        return

    await callback.answer("Mengecek...")

    try:
        client = TelegramClient(StringSession(account['session_string']), API_ID, API_HASH)
        await client.connect()

        if await client.is_user_authorized():
            me = await client.get_me()
            status = "aktif"
            name = f"{me.first_name or ''} {me.last_name or ''}".strip()
            username = f"@{me.username}" if me.username else "-"
        else:
            status = "expired, login ulang"
            name = account['name']
            username = "-"

        await client.disconnect()
        text = (
            f"<b>Status Akun</b>\n\n"
            f"nama: {name}\nusername: {username}\n"
            f"nomor: <code>{account['phone']}</code>\nstatus: {status}"
        )
    except Exception as e:
        text = f"<b>Status Akun</b>\n\nerror: <code>{str(e)[:200]}</code>"

    await send_clean(callback, text, account_menu_kb(True))


@router.callback_query(F.data == "account_delete")
async def cb_account_delete(callback: CallbackQuery):
    user_id = callback.from_user.id
    await send_clean(callback, "Yakin hapus akun sebar?", account_confirm_delete_kb())
    await callback.answer()


@router.callback_query(F.data == "account_confirm_delete")
async def cb_account_confirm_delete(callback: CallbackQuery):
    user_id = callback.from_user.id
    await delete_account(user_id)
    await send_clean(callback, "Akun dihapus.", back_to_main_kb())
    await callback.answer()
