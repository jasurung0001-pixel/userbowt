from aiogram.fsm.state import State, StatesGroup


class AccountStates(StatesGroup):
    waiting_phone = State()
    waiting_code = State()
    waiting_password = State()


class GroupStates(StatesGroup):
    waiting_links = State()


class SetlistStates(StatesGroup):
    choosing_type = State()        # Pilih forward atau biasa
    waiting_forward_link = State() # Menunggu link postingan channel
    waiting_message = State()      # Menunggu pesan biasa (teks/foto/video)


class SettingsStates(StatesGroup):
    waiting_delay_min = State()
    waiting_delay_max = State()
    waiting_interval = State()
