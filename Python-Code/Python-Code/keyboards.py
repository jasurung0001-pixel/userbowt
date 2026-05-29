from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


# ===== MAIN MENU =====

def main_menu_kb(is_spreading=False):
    buttons = [
        [InlineKeyboardButton(text="Login Akun", callback_data="account_menu")],
        [InlineKeyboardButton(text="Setlist", callback_data="setlist_menu")],
        [
            InlineKeyboardButton(text="Add Grup", callback_data="groups_menu"),
            InlineKeyboardButton(text="Hapus Grup", callback_data="groups_delete_menu"),
        ],
    ]
    if is_spreading:
        buttons.append([InlineKeyboardButton(text="Stop Sebar", callback_data="spread_stop")])
    else:
        buttons.append([InlineKeyboardButton(text="Sebar", callback_data="spread_start_confirm")])
    buttons.append([
        InlineKeyboardButton(text="Pengaturan", callback_data="settings_menu"),
        InlineKeyboardButton(text="Statistik", callback_data="stats_menu"),
    ])
    buttons.append([InlineKeyboardButton(text="Cara Pakai", callback_data="help")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def back_to_main_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Kembali", callback_data="main_menu")]
    ])


def cancel_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Batal", callback_data="cancel")]
    ])


# ===== ACCOUNT =====

def account_menu_kb(has_account=False):
    buttons = []
    if has_account:
        buttons.append([InlineKeyboardButton(text="Cek Status", callback_data="account_status")])
        buttons.append([InlineKeyboardButton(text="Hapus Akun", callback_data="account_delete")])
    else:
        buttons.append([InlineKeyboardButton(text="Tambah Akun", callback_data="account_add")])
    buttons.append([InlineKeyboardButton(text="Kembali", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def account_confirm_delete_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Ya, Hapus", callback_data="account_confirm_delete"),
            InlineKeyboardButton(text="Batal", callback_data="account_menu"),
        ]
    ])


# ===== SETLIST =====

def setlist_menu_kb(has_setlist=False):
    buttons = [
        [InlineKeyboardButton(text="Forward", callback_data="setlist_forward")],
        [InlineKeyboardButton(text="Biasa", callback_data="setlist_biasa")],
    ]
    if has_setlist:
        buttons.append([
            InlineKeyboardButton(text="Lihat", callback_data="setlist_view"),
            InlineKeyboardButton(text="Hapus", callback_data="setlist_delete"),
        ])
    buttons.append([InlineKeyboardButton(text="Kembali", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def back_to_setlist_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Kembali", callback_data="setlist_menu")]
    ])


# ===== GROUPS =====

def groups_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Tambah Grup", callback_data="groups_add")],
        [InlineKeyboardButton(text="Daftar Grup", callback_data="groups_list")],
        [InlineKeyboardButton(text="Kembali", callback_data="main_menu")]
    ])


def groups_delete_menu_kb(groups):
    buttons = []
    for g in groups[:20]:
        title = g['title'] or f"Grup {g['group_id']}"
        buttons.append([
            InlineKeyboardButton(text=f"{title[:35]}", callback_data=f"group_delete:{g['id']}")
        ])
    if len(groups) > 20:
        buttons.append([InlineKeyboardButton(text=f"... +{len(groups)-20} lainnya", callback_data="noop")])
    buttons.append([InlineKeyboardButton(text="Hapus Semua", callback_data="groups_delete_all")])
    buttons.append([InlineKeyboardButton(text="Kembali", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def groups_list_kb(groups, page=0, per_page=8):
    buttons = []
    start = page * per_page
    end = start + per_page
    page_groups = groups[start:end]

    for g in page_groups:
        title = g['title'] or f"Grup {g['group_id']}"
        buttons.append([
            InlineKeyboardButton(text=f"{title[:35]}", callback_data=f"group_info:{g['id']}"),
        ])

    nav_buttons = []
    total_pages = max(1, (len(groups) + per_page - 1) // per_page)
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(text="<", callback_data=f"groups_page:{page - 1}"))
    nav_buttons.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav_buttons.append(InlineKeyboardButton(text=">", callback_data=f"groups_page:{page + 1}"))
    if len(groups) > per_page:
        buttons.append(nav_buttons)

    buttons.append([InlineKeyboardButton(text="Kembali", callback_data="groups_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def groups_confirm_delete_all_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Ya, Hapus Semua", callback_data="groups_confirm_delete_all"),
            InlineKeyboardButton(text="Batal", callback_data="main_menu"),
        ]
    ])


def back_to_groups_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Kembali", callback_data="groups_menu")]
    ])


# ===== SPREAD =====

def spread_confirm_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Mulai", callback_data="spread_go"),
            InlineKeyboardButton(text="Batal", callback_data="main_menu"),
        ]
    ])


def spread_running_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Stop", callback_data="spread_stop")]
    ])


# ===== SETTINGS =====

def settings_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Delay Min", callback_data="setting_delay_min")],
        [InlineKeyboardButton(text="Delay Max", callback_data="setting_delay_max")],
        [InlineKeyboardButton(text="Interval Sebar", callback_data="setting_interval")],
        [InlineKeyboardButton(text="Kembali", callback_data="main_menu")]
    ])


def back_to_settings_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Kembali", callback_data="settings_menu")]
    ])


# ===== STATS =====

def stats_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Dashboard", callback_data="stats_dashboard")],
        [InlineKeyboardButton(text="Riwayat", callback_data="stats_history")],
        [InlineKeyboardButton(text="Kembali", callback_data="main_menu")]
    ])


def back_to_stats_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Kembali", callback_data="stats_menu")]
    ])
