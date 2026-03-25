from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from bot.texts import SERVICES


BTN_ABOUT = "О нас"
BTN_SERVICES = "Услуги и цены"
BTN_FAQ = "FAQ (Частые вопросы)"
BTN_LEAD = "Оставить заявку"
BTN_MANAGER = "Связаться с менеджером"
BTN_ADMIN = "Админ-панель"
BTN_BROADCAST = "Сделать рассылку"
BTN_STATS = "Статистика"
BTN_BACK_TO_MAIN = "В главное меню"
BTN_CANCEL = "Отмена"
BTN_SHARE_CONTACT = "Поделиться номером"


def main_menu(is_admin: bool = False) -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text=BTN_ABOUT), KeyboardButton(text=BTN_SERVICES)],
        [KeyboardButton(text=BTN_FAQ), KeyboardButton(text=BTN_LEAD)],
        [KeyboardButton(text=BTN_MANAGER)],
    ]
    if is_admin:
        rows.append([KeyboardButton(text=BTN_ADMIN)])

    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def admin_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_BROADCAST), KeyboardButton(text=BTN_STATS)],
            [KeyboardButton(text=BTN_BACK_TO_MAIN)],
        ],
        resize_keyboard=True,
    )


def cancel_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_CANCEL)]],
        resize_keyboard=True,
    )


def contact_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_SHARE_CONTACT, request_contact=True)],
            [KeyboardButton(text=BTN_CANCEL)],
        ],
        resize_keyboard=True,
    )


def services_keyboard() -> ReplyKeyboardMarkup:
    rows = []
    row = []
    for service in SERVICES:
        row.append(KeyboardButton(text=service))
        if len(row) == 2:
            rows.append(row)
            row = []

    if row:
        rows.append(row)

    rows.append([KeyboardButton(text=BTN_CANCEL)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)
