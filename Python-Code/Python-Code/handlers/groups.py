from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.messages import ImportChatInviteRequest

from states import GroupStates
from keyboards import (
    groups_menu_kb, groups_list_kb, groups_delete_menu_kb,
    groups_confirm_delete_all_kb, back_to_groups_kb, back_to_main_kb, cancel_kb
)
from database import (
    get_account, add_group, get_all_groups,
    get_group_count, delete_group, delete_all_groups
)
from config import API_ID, API_HASH
from utils import send_clean

router = Router()


@router.callback_query(F.data == "groups_menu")
async def cb_groups_menu(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    await state.clear()
    count = await get_group_count(user_id)
    text = f"<b>Grup Target</b>\n\nTotal: {count}"
    await send_clean(callback, text, groups_menu_kb())
    await callback.answer()


@router.callback_query(F.data == "groups_add")
async def cb_groups_add(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    account = await get_account(user_id)
    if not account:
        await callback.answer("Login akun dulu", show_alert=True)
        return

    await state.set_state(GroupStates.waiting_links)
    text = (
        "<b>Tambah Grup</b>\n\n"
        "Kirim link grup, bisa banyak (pisah per baris).\n\n"
        "<code>https://t.me/namagrup</code>\n"
        "<code>https://t.me/+invitecode</code>\n"
        "<code>@namagrup</code>"
    )
    await send_clean(callback, text, cancel_kb())
    await callback.answer()


@router.message(GroupStates.waiting_links)
async def process_group_links(message: Message, state: FSMContext):
    user_id = message.from_user.id
    await state.clear()

    account = await get_account(user_id)
    if not account:
        await message.answer("Tidak ada akun.", reply_markup=back_to_main_kb(), parse_mode="HTML")
        return

    links = [line.strip() for line in message.text.strip().split('\n') if line.strip()]
    if not links:
        await message.answer("Tidak ada link.", reply_markup=back_to_groups_kb(), parse_mode="HTML")
        return

    progress_msg = await message.answer(f"Memproses {len(links)} link...")
    results = []
    client = TelegramClient(StringSession(account['session_string']), API_ID, API_HASH)

    try:
        await client.connect()

        for i, link in enumerate(links):
            try:
                link_clean = link.strip()

                if '/+' in link_clean or '/joinchat/' in link_clean:
                    if '/+' in link_clean:
                        hash_part = link_clean.split('/+')[-1].strip('/')
                    else:
                        hash_part = link_clean.split('/joinchat/')[-1].strip('/')
                    try:
                        updates = await client(ImportChatInviteRequest(hash_part))
                        chat = updates.chats[0]
                        await add_group(user_id, chat.id, chat.title, link_clean)
                        results.append(f"+ {chat.title}")
                    except Exception as e:
                        if "already" in str(e).lower():
                            entity = await client.get_entity(link_clean)
                            title = getattr(entity, 'title', str(entity.id))
                            await add_group(user_id, entity.id, title, link_clean)
                            results.append(f"+ {title} (sudah join)")
                        else:
                            raise e

                elif link_clean.startswith('@') or 't.me/' in link_clean:
                    if 't.me/' in link_clean:
                        username = link_clean.split('t.me/')[-1].strip('/')
                        if username.startswith('+') or username.startswith('joinchat/'):
                            continue
                    else:
                        username = link_clean.lstrip('@')

                    entity = await client.get_entity(username)
                    title = getattr(entity, 'title', username)
                    try:
                        await client(JoinChannelRequest(entity))
                    except Exception:
                        pass
                    await add_group(user_id, entity.id, title, link_clean)
                    results.append(f"+ {title}")
                else:
                    results.append(f"- {link_clean[:30]} (format salah)")

            except Exception as e:
                results.append(f"- {link_clean[:25]} ({str(e)[:40]})")

            if (i + 1) % 3 == 0 or i == len(links) - 1:
                try:
                    await progress_msg.edit_text(f"Memproses... ({i + 1}/{len(links)})")
                except Exception:
                    pass

        await client.disconnect()
    except Exception as e:
        try:
            await client.disconnect()
        except Exception:
            pass
        await message.answer(
            f"Error: <code>{str(e)[:200]}</code>",
            reply_markup=back_to_main_kb(), parse_mode="HTML"
        )
        return

    success = sum(1 for r in results if r.startswith("+"))
    fail_count = len(results) - success
    result_text = "\n".join(results)

    text = f"<b>Hasil</b>\n\nberhasil: {success}\ngagal: {fail_count}\n\n{result_text}"
    try:
        await progress_msg.delete()
    except Exception:
        pass
    await message.answer(text, reply_markup=back_to_main_kb(), parse_mode="HTML")


@router.callback_query(F.data == "groups_delete_menu")
async def cb_groups_delete_menu(callback: CallbackQuery):
    user_id = callback.from_user.id
    groups = await get_all_groups(user_id)
    if not groups:
        await callback.answer("Tidak ada grup", show_alert=True)
        return

    text = f"<b>Hapus Grup</b>\n\nPilih grup yang ingin dihapus. ({len(groups)})"
    await send_clean(callback, text, groups_delete_menu_kb(groups))
    await callback.answer()


@router.callback_query(F.data.startswith("group_delete:"))
async def cb_group_delete(callback: CallbackQuery):
    user_id = callback.from_user.id
    gid = int(callback.data.split(":")[1])
    await delete_group(user_id, gid)

    groups = await get_all_groups(user_id)
    if not groups:
        await send_clean(callback, "Semua grup dihapus.", back_to_main_kb())
    else:
        text = f"<b>Hapus Grup</b>\n\nPilih grup yang ingin dihapus. ({len(groups)})"
        await send_clean(callback, text, groups_delete_menu_kb(groups))
    await callback.answer("Dihapus")


@router.callback_query(F.data == "groups_list")
async def cb_groups_list(callback: CallbackQuery):
    user_id = callback.from_user.id
    groups = await get_all_groups(user_id)
    if not groups:
        await send_clean(callback, "<b>Daftar Grup</b>\n\nBelum ada.", back_to_groups_kb())
        await callback.answer()
        return

    text = f"<b>Daftar Grup</b> ({len(groups)})"
    await send_clean(callback, text, groups_list_kb(groups))
    await callback.answer()


@router.callback_query(F.data.startswith("groups_page:"))
async def cb_groups_page(callback: CallbackQuery):
    user_id = callback.from_user.id
    page = int(callback.data.split(":")[1])
    groups = await get_all_groups(user_id)
    text = f"<b>Daftar Grup</b> ({len(groups)})"
    await send_clean(callback, text, groups_list_kb(groups, page))
    await callback.answer()


@router.callback_query(F.data.startswith("group_info:"))
async def cb_group_info(callback: CallbackQuery):
    await callback.answer()


@router.callback_query(F.data == "groups_delete_all")
async def cb_groups_delete_all(callback: CallbackQuery):
    user_id = callback.from_user.id
    count = await get_group_count(user_id)
    if count == 0:
        await callback.answer("Tidak ada grup", show_alert=True)
        return
    await send_clean(callback, f"Yakin hapus semua {count} grup?", groups_confirm_delete_all_kb())
    await callback.answer()


@router.callback_query(F.data == "groups_confirm_delete_all")
async def cb_confirm_delete_all(callback: CallbackQuery):
    user_id = callback.from_user.id
    await delete_all_groups(user_id)
    await send_clean(callback, "Semua grup dihapus.", back_to_main_kb())
    await callback.answer()
