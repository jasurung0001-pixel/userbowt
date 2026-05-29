from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from states import SettingsStates
from keyboards import settings_menu_kb, back_to_settings_kb, cancel_kb
from database import get_all_settings, get_setting, set_setting
from utils import send_clean

router = Router()


@router.callback_query(F.data == "settings_menu")
async def cb_settings_menu(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    await state.clear()
    s = await get_all_settings(user_id)
    text = (
        f"<b>Pengaturan</b>\n\n"
        f"delay min: {s.get('delay_min', '5')}s\n"
        f"delay max: {s.get('delay_max', '15')}s\n"
        f"interval: {s.get('interval', '45')} menit\n\n"
        f"delay = jeda antar grup\n"
        f"interval = jeda sebelum sebar ulang"
    )
    await send_clean(callback, text, settings_menu_kb())
    await callback.answer()


@router.callback_query(F.data == "setting_delay_min")
async def cb_delay_min(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    current = await get_setting(user_id, 'delay_min') or '5'
    await state.set_state(SettingsStates.waiting_delay_min)
    text = f"<b>Delay Minimum</b>\n\nSekarang: {current}s\nMasukkan nilai baru (detik):"
    await send_clean(callback, text, cancel_kb())
    await callback.answer()


@router.message(SettingsStates.waiting_delay_min)
async def process_delay_min(message: Message, state: FSMContext):
    user_id = message.from_user.id
    try:
        value = float(message.text.strip())
        if value < 1 or value > 300:
            await message.answer("Masukkan 1-300.", reply_markup=cancel_kb(), parse_mode="HTML")
            return
        await set_setting(user_id, 'delay_min', value)
        await state.clear()
        await message.answer(f"Delay min: {value}s", reply_markup=back_to_settings_kb(), parse_mode="HTML")
    except ValueError:
        await message.answer("Angka tidak valid.", reply_markup=cancel_kb(), parse_mode="HTML")


@router.callback_query(F.data == "setting_delay_max")
async def cb_delay_max(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    current = await get_setting(user_id, 'delay_max') or '15'
    await state.set_state(SettingsStates.waiting_delay_max)
    text = f"<b>Delay Maksimum</b>\n\nSekarang: {current}s\nMasukkan nilai baru (detik):"
    await send_clean(callback, text, cancel_kb())
    await callback.answer()


@router.message(SettingsStates.waiting_delay_max)
async def process_delay_max(message: Message, state: FSMContext):
    user_id = message.from_user.id
    try:
        value = float(message.text.strip())
        if value < 1 or value > 300:
            await message.answer("Masukkan 1-300.", reply_markup=cancel_kb(), parse_mode="HTML")
            return
        await set_setting(user_id, 'delay_max', value)
        await state.clear()
        await message.answer(f"Delay max: {value}s", reply_markup=back_to_settings_kb(), parse_mode="HTML")
    except ValueError:
        await message.answer("Angka tidak valid.", reply_markup=cancel_kb(), parse_mode="HTML")


@router.callback_query(F.data == "setting_interval")
async def cb_interval(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    current = await get_setting(user_id, 'interval') or '45'
    await state.set_state(SettingsStates.waiting_interval)
    text = f"<b>Interval Sebar</b>\n\nSekarang: {current} menit\nMasukkan nilai baru (menit):"
    await send_clean(callback, text, cancel_kb())
    await callback.answer()


@router.message(SettingsStates.waiting_interval)
async def process_interval(message: Message, state: FSMContext):
    user_id = message.from_user.id
    try:
        value = int(message.text.strip())
        if value < 5 or value > 1440:
            await message.answer("Masukkan 5-1440.", reply_markup=cancel_kb(), parse_mode="HTML")
            return
        await set_setting(user_id, 'interval', value)
        await state.clear()
        await message.answer(f"Interval: {value} menit", reply_markup=back_to_settings_kb(), parse_mode="HTML")
    except ValueError:
        await message.answer("Angka tidak valid.", reply_markup=cancel_kb(), parse_mode="HTML")
