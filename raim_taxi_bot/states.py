from aiogram.fsm.state import State, StatesGroup


class RegisterState(StatesGroup):
    language = State()
    phone = State()


class OrderState(StatesGroup):
    pickup = State()
    dropoff = State()
    notes = State()
    tariff = State()
    confirm = State()


class SettingsState(StatesGroup):
    change_phone = State()


class AdminState(StatesGroup):
    add_driver_id = State()
    add_driver_name = State()
    add_driver_phone = State()
    add_driver_car = State()
