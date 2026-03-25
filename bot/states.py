from aiogram.fsm.state import State, StatesGroup


class LeadForm(StatesGroup):
    name = State()
    phone = State()
    service = State()
    preferred_time = State()


class AdminBroadcast(StatesGroup):
    message = State()
