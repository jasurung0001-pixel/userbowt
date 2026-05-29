import re

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.utils.text_decorations import HtmlDecoration

from states import SetlistStates
from keyboards import setlist_menu_kb, back_to_setlist_kb, cancel_kb, back_to_main_kb
from database import get_setlist, save_setlist_forward, save_setlist_biasa, delete_setlist
from utils import send_clean

router = Router()
html_dec = HtmlDecoration()


@router.callback_query(F.data == "setlist_menu")
async def cb_setlist_menu(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    await state.clear()
    setlist = await get_setlist(user_id)

    if setlist:
        if setlist['type'] == 'forward':
            info = f"forward — {setlist['forward_link']}"
        else:
            preview = (setlist['text_content'] or setlist['caption'] or '')[:80]
            media = f" + {setlist['media_type']}" if setlist['media_type'] else ""
            info = f"biasa{media}\n{preview}"
        text = f"<b>Setlist</b>\n\naktif: {info}"
    else:
        text = "<b>Setlist</b>\n\nBelum ada. Pilih jenis pesan."

    await send_clean(callback, text, setlist_menu_kb(bool(setlist)))
    await callback.answer()


@router.callback_query(F.data == "setlist_forward")
async def cb_setlist_forward(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    await state.set_state(SetlistStates.waiting_forward_link)
    text = (
        "<b>Setlist Forward</b>\n\n"
        "Kirim link postingan channel.\n\n"
        "Contoh:\n<code>https://t.me/namachannel/123</code>"
    )
    await send_clean(callback, text, cancel_kb())
    await callback.answer()


@router.message(SetlistStates.waiting_forward_link)
async def process_forward_link(message: Message, state: FSMContext):
    user_id = message.from_user.id
    link = message.text.strip()

    match_public = re.match(r'https?://t\.me/([^/]+)/(\d+)', link)
    match_private = re.match(r'https?://t\.me/c/(\d+)/(\d+)', link)

    if match_private:
        channel_ref = match_private.group(1)
        msg_id = int(match_private.group(2))
        await save_setlist_forward(user_id, link, channel_ref, msg_id)
    elif match_public:
        channel_username = match_public.group(1)
        msg_id = int(match_public.group(2))
        if channel_username == 'c':
            await message.answer("Format tidak valid.", reply_markup=cancel_kb(), parse_mode="HTML")
            return
        await save_setlist_forward(user_id, link, channel_username, msg_id)
    else:
        await message.answer(
            "Format tidak valid.\nContoh: <code>https://t.me/channel/123</code>",
            reply_markup=cancel_kb(), parse_mode="HTML"
        )
        return

    await state.clear()
    await message.answer(
        f"Setlist tersimpan.\n\nforward: <code>{link}</code>",
        reply_markup=back_to_main_kb(), parse_mode="HTML"
    )


@router.callback_query(F.data == "setlist_biasa")
async def cb_setlist_biasa(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    await state.set_state(SetlistStates.waiting_message)
    text = (
        "<b>Setlist Biasa</b>\n\n"
        "Kirim pesan promosi.\n"
        "Bisa teks, foto + caption, atau video + caption.\n"
        "Langsung kirim, otomatis tersimpan."
    )
    await send_clean(callback, text, cancel_kb())
    await callback.answer()


@router.message(SetlistStates.waiting_message)
async def process_biasa_message(message: Message, state: FSMContext):
    user_id = message.from_user.id
    text_content = ""
    caption = ""
    media_type = ""
    file_id = ""

    if message.photo:
        media_type = "foto"
        file_id = message.photo[-1].file_id
        if message.caption:
            caption = html_dec.unparse(message.caption, message.caption_entities or [])
    elif message.video:
        media_type = "video"
        file_id = message.video.file_id
        if message.caption:
            caption = html_dec.unparse(message.caption, message.caption_entities or [])
    elif message.document:
        media_type = "dokumen"
        file_id = message.document.file_id
        if message.caption:
            caption = html_dec.unparse(message.caption, message.caption_entities or [])
    elif message.animation:
        media_type = "gif"
        file_id = message.animation.file_id
        if message.caption:
            caption = html_dec.unparse(message.caption, message.caption_entities or [])
    elif message.text:
        text_content = message.html_text
    else:
        await message.answer("Format tidak didukung.", reply_markup=cancel_kb(), parse_mode="HTML")
        return

    await save_setlist_biasa(user_id, text_content, caption, media_type, file_id)
    await state.clear()

    preview = (text_content or caption or "")[:80]
    media_label = f" + {media_type}" if media_type else ""
    await message.answer(
        f"Setlist tersimpan.{media_label}\n\n{preview}",
        reply_markup=back_to_main_kb(), parse_mode="HTML"
    )


@router.callback_query(F.data == "setlist_view")
async def cb_setlist_view(callback: CallbackQuery):
    user_id = callback.from_user.id
    setlist = await get_setlist(user_id)
    if not setlist:
        await callback.answer("Tidak ada setlist", show_alert=True)
        return

    if setlist['type'] == 'forward':
        text = f"<b>Setlist</b>\n\njenis: forward\nlink: <code>{setlist['forward_link']}</code>"
    else:
        content = setlist['text_content'] or setlist['caption'] or '-'
        media = f"\nmedia: {setlist['media_type']}" if setlist['media_type'] else ""
        text = f"<b>Setlist</b>\n\njenis: biasa{media}\n\n{content}"

    await send_clean(callback, text, back_to_setlist_kb())
    await callback.answer()


@router.callback_query(F.data == "setlist_delete")
async def cb_setlist_delete(callback: CallbackQuery):
    user_id = callback.from_user.id
    await delete_setlist(user_id)
    await send_clean(callback, "Setlist dihapus.", back_to_main_kb())
    await callback.answer()
