import asyncio
import random
import os
import time
import logging

from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery

from keyboards import spread_confirm_kb, spread_running_kb, back_to_main_kb
from database import (
    get_account, get_all_groups, get_group_count, get_setlist,
    create_spread_history, update_spread_history, get_setting
)
from config import API_ID, API_HASH
from utils import send_clean

from telethon import TelegramClient
from telethon.sessions import StringSession

router = Router()
logger = logging.getLogger(__name__)

# Global spread control per user_id
_spread_control = {}

def get_spread_control(user_id):
    if user_id not in _spread_control:
        _spread_control[user_id] = {'is_running': False, 'should_stop': False}
    return _spread_control[user_id]


@router.callback_query(F.data == "spread_start_confirm")
async def cb_spread_start_confirm(callback: CallbackQuery):
    user_id = callback.from_user.id
    ctrl = get_spread_control(user_id)
    if ctrl['is_running']:
        await callback.answer("Sebar sedang berjalan", show_alert=True)
        return

    account = await get_account(user_id)
    if not account:
        await callback.answer("Login akun dulu", show_alert=True)
        return

    setlist = await get_setlist(user_id)
    if not setlist:
        await callback.answer("Buat Setlist dulu", show_alert=True)
        return

    count = await get_group_count(user_id)
    if count == 0:
        await callback.answer("Tambah grup dulu", show_alert=True)
        return

    interval = int(await get_setting(user_id, 'interval') or 45)
    delay_min = float(await get_setting(user_id, 'delay_min') or 5)
    delay_max = float(await get_setting(user_id, 'delay_max') or 15)

    if setlist['type'] == 'forward':
        sl = f"forward — {setlist['forward_link'][:35]}"
    else:
        preview = (setlist['text_content'] or setlist['caption'] or '')[:35]
        media = f" + {setlist['media_type']}" if setlist['media_type'] else ""
        sl = f"biasa{media} — {preview}"

    text = (
        f"<b>Konfirmasi Sebar</b>\n\n"
        f"setlist: {sl}\n"
        f"grup: {count}\n"
        f"delay: {delay_min}-{delay_max}s\n"
        f"interval: {interval} menit\n\n"
        f"Langsung kirim 1x, lalu ulang setiap {interval} menit."
    )
    await send_clean(callback, text, spread_confirm_kb())
    await callback.answer()


@router.callback_query(F.data == "spread_go")
async def cb_spread_go(callback: CallbackQuery):
    user_id = callback.from_user.id
    ctrl = get_spread_control(user_id)
    if ctrl['is_running']:
        await callback.answer("Sudah berjalan", show_alert=True)
        return

    await callback.answer()

    bot = callback.message.bot
    chat_id = callback.message.chat.id

    try:
        await callback.message.delete()
    except Exception:
        pass

    status_msg = await bot.send_message(
        chat_id, "Memulai sebar...", reply_markup=spread_running_kb(), parse_mode="HTML"
    )

    asyncio.create_task(_spread_loop(bot, chat_id, status_msg.message_id, user_id))


@router.callback_query(F.data == "spread_stop")
async def cb_spread_stop(callback: CallbackQuery):
    user_id = callback.from_user.id
    ctrl = get_spread_control(user_id)
    if ctrl['is_running']:
        ctrl['should_stop'] = True
        await callback.answer("Menghentikan...", show_alert=True)
    else:
        await callback.answer("Tidak ada sebar aktif")


async def _spread_loop(bot: Bot, chat_id: int, status_msg_id: int, user_id: int):
    """Loop: sebar langsung 1x, lalu tunggu interval, sebar lagi."""
    ctrl = get_spread_control(user_id)
    ctrl['is_running'] = True
    ctrl['should_stop'] = False

    round_num = 0

    while not ctrl['should_stop']:
        round_num += 1

        account = await get_account(user_id)
        setlist = await get_setlist(user_id)
        groups = await get_all_groups(user_id)

        if not account or not setlist or not groups:
            await _safe_edit(bot, chat_id, status_msg_id,
                "Sebar dihentikan — data tidak lengkap.", back_to_main_kb())
            break

        interval = int(await get_setting(user_id, 'interval') or 45)
        delay_min = float(await get_setting(user_id, 'delay_min') or 5)
        delay_max = float(await get_setting(user_id, 'delay_max') or 15)

        # Jalankan 1 round
        success, fail, errors = await _run_one_round(
            bot, chat_id, status_msg_id, user_id,
            account, setlist, groups,
            delay_min, delay_max, round_num
        )

        if ctrl['should_stop']:
            break

        # Simpan history
        preview = _get_setlist_preview(setlist)
        history_id = await create_spread_history(user_id, preview, len(groups))
        await update_spread_history(history_id, success, fail, 'completed')

        # Tampilkan hasil + error detail
        error_text = ""
        if errors:
            error_lines = errors[:5]
            error_text = "\n\nerror:\n" + "\n".join(error_lines)
            if len(errors) > 5:
                error_text += f"\n...+{len(errors)-5} lainnya"

        # Tunggu interval
        await _safe_edit(bot, chat_id, status_msg_id,
            f"<b>Ronde #{round_num} selesai</b>\n\n"
            f"berhasil: {success} | gagal: {fail}"
            f"{error_text}\n\n"
            f"Sebar berikutnya dalam {interval} menit.",
            spread_running_kb()
        )

        wait_seconds = interval * 60
        for remaining in range(wait_seconds, 0, -30):
            if ctrl['should_stop']:
                break
            await asyncio.sleep(min(30, remaining))

            if not ctrl['should_stop'] and remaining > 30:
                mins_left = remaining // 60
                try:
                    await _safe_edit(bot, chat_id, status_msg_id,
                        f"<b>Ronde #{round_num} selesai</b>\n\n"
                        f"berhasil: {success} | gagal: {fail}\n\n"
                        f"Sebar berikutnya dalam ~{mins_left} menit.",
                        spread_running_kb()
                    )
                except Exception:
                    pass

    # Selesai
    ctrl['is_running'] = False
    ctrl['should_stop'] = False

    await _safe_edit(bot, chat_id, status_msg_id,
        f"<b>Sebar dihentikan</b>\n\nTotal ronde: {round_num}",
        back_to_main_kb()
    )


async def _run_one_round(
    bot, chat_id, status_msg_id, user_id,
    account, setlist, groups,
    delay_min, delay_max, round_num
):
    success = 0
    fail = 0
    errors = []

    ctrl = get_spread_control(user_id)

    client = TelegramClient(StringSession(account['session_string']), API_ID, API_HASH)
    try:
        await client.connect()
        if not await client.is_user_authorized():
            await _safe_edit(bot, chat_id, status_msg_id,
                "Akun expired, login ulang.", back_to_main_kb())
            return 0, len(groups), ["session expired"]
    except Exception as e:
        logger.error(f"Connect error: {e}")
        await _safe_edit(bot, chat_id, status_msg_id,
            f"Gagal konek: <code>{str(e)[:150]}</code>", back_to_main_kb())
        return 0, len(groups), [str(e)]

    # Download media jika biasa + ada file
    media_path = None
    if setlist['type'] == 'biasa' and setlist['file_id']:
        try:
            os.makedirs('temp', exist_ok=True)
            file = await bot.get_file(setlist['file_id'])
            ext = os.path.splitext(file.file_path or '')[1] or '.bin'
            media_path = f"temp/spread_{user_id}_{int(time.time())}{ext}"
            await bot.download_file(file.file_path, media_path)
        except Exception as e:
            logger.error(f"Media download error: {e}")
            await _safe_edit(bot, chat_id, status_msg_id,
                f"Gagal download media: <code>{str(e)[:150]}</code>", back_to_main_kb())
            await client.disconnect()
            return 0, len(groups), [str(e)]

    # Resolve forward source
    forward_entity = None
    if setlist['type'] == 'forward':
        try:
            channel_ref = setlist['forward_channel']
            if channel_ref.isdigit():
                forward_entity = int(f"-100{channel_ref}")
            else:
                forward_entity = await client.get_entity(channel_ref)
        except Exception as e:
            logger.error(f"Channel resolve error: {e}")
            await _safe_edit(bot, chat_id, status_msg_id,
                f"Gagal akses channel: <code>{str(e)[:150]}</code>", back_to_main_kb())
            await client.disconnect()
            return 0, len(groups), [str(e)]

    await _safe_edit(bot, chat_id, status_msg_id,
        f"<b>Sebar ronde #{round_num}</b>\n\n0/{len(groups)}",
        spread_running_kb()
    )

    for i, group in enumerate(groups):
        if ctrl['should_stop']:
            break

        group_title = group['title'] or str(group['group_id'])
        try:
            # Coba langsung pakai peer ID
            peer_id = int(group['group_id'])
            try:
                target = await client.get_entity(peer_id)
            except Exception:
                # Kalau gagal, coba dengan -100 prefix (channel/supergroup)
                try:
                    target = await client.get_entity(int(f"-100{abs(peer_id)}"))
                except Exception:
                    # Coba dari link/username
                    if group['link']:
                        link = group['link'].strip()
                        if 't.me/' in link:
                            username = link.split('t.me/')[-1].strip('/')
                            if not username.startswith('+'):
                                target = await client.get_entity(username)
                            else:
                                raise Exception("private group, ID not resolved")
                        elif link.startswith('@'):
                            target = await client.get_entity(link)
                        else:
                            raise Exception("cannot resolve group")
                    else:
                        raise Exception("cannot resolve group ID")

            if setlist['type'] == 'forward':
                await client.forward_messages(
                    target, int(setlist['forward_msg_id']), forward_entity
                )
            elif media_path:
                await client.send_file(
                    target, media_path,
                    caption=setlist['caption'] or '',
                    parse_mode='html'
                )
            else:
                await client.send_message(
                    target, setlist['text_content'],
                    parse_mode='html'
                )
            success += 1
        except Exception as e:
            fail += 1
            err_msg = f"{group_title[:20]}: {str(e)[:50]}"
            errors.append(err_msg)
            logger.warning(f"Spread error [{group_title}]: {e}")

        if (i + 1) % 5 == 0 or i == len(groups) - 1:
            try:
                await _safe_edit(bot, chat_id, status_msg_id,
                    f"<b>Sebar ronde #{round_num}</b>\n\n"
                    f"{i + 1}/{len(groups)} | berhasil: {success} | gagal: {fail}",
                    spread_running_kb()
                )
            except Exception:
                pass

        if i < len(groups) - 1 and not ctrl['should_stop']:
            delay = random.uniform(delay_min, delay_max)
            await asyncio.sleep(delay)

    try:
        await client.disconnect()
    except Exception:
        pass

    if media_path and os.path.exists(media_path):
        try:
            os.remove(media_path)
        except Exception:
            pass

    return success, fail, errors


def _get_setlist_preview(setlist) -> str:
    if setlist['type'] == 'forward':
        return f"forward: {setlist['forward_link'][:80]}"
    return (setlist['text_content'] or setlist['caption'] or 'biasa')[:80]


_last_edit_text = {}

async def _safe_edit(bot, chat_id, message_id, text, reply_markup):
    key = f"{chat_id}:{message_id}"
    if _last_edit_text.get(key) == text:
        return
    try:
        await bot.edit_message_text(
            text, chat_id=chat_id, message_id=message_id,
            reply_markup=reply_markup, parse_mode="HTML"
        )
        _last_edit_text[key] = text
    except Exception:
        pass
