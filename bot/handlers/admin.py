from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from bot.config import Config
from bot.database import Database
from bot.keyboards.reply import (
    BTN_ADMIN,
    BTN_BROADCAST,
    BTN_CANCEL,
    BTN_STATS,
    admin_menu,
    cancel_keyboard,
    main_menu,
)
from bot.states import AdminBroadcast


router = Router(name="admin")


def is_admin(config: Config, user_id: int) -> bool:
    return user_id in config.admin_ids


@router.message(AdminBroadcast.message, F.text == BTN_CANCEL)
async def cancel_broadcast(
    message: Message,
    state: FSMContext,
    config: Config,
) -> None:
    if not is_admin(config, message.from_user.id):
        return

    await state.clear()
    await message.answer("Рассылка отменена.", reply_markup=admin_menu())


@router.message(Command("admin"))
@router.message(F.text == BTN_ADMIN)
async def admin_panel(message: Message, config: Config, db: Database) -> None:
    if not is_admin(config, message.from_user.id):
        return

    await db.upsert_user(message.from_user)
    await message.answer(
        "Админ-панель. Выберите действие:",
        reply_markup=admin_menu(),
    )


@router.message(F.text == BTN_STATS)
async def admin_stats(message: Message, config: Config, db: Database) -> None:
    if not is_admin(config, message.from_user.id):
        return

    stats = await db.get_stats()
    await message.answer(
        "<b>Статистика</b>\n\n"
        f"Всего пользователей: {stats['users_total']}\n"
        f"Всего заявок: {stats['leads_total']}",
        reply_markup=admin_menu(),
    )


@router.message(F.text == BTN_BROADCAST)
async def start_broadcast(message: Message, state: FSMContext, config: Config) -> None:
    if not is_admin(config, message.from_user.id):
        return

    await state.set_state(AdminBroadcast.message)
    await message.answer(
        "Пришлите текст рассылки одним сообщением.",
        reply_markup=cancel_keyboard(),
    )


@router.message(AdminBroadcast.message, F.text)
async def process_broadcast(
    message: Message,
    state: FSMContext,
    config: Config,
    db: Database,
) -> None:
    if not is_admin(config, message.from_user.id):
        return

    broadcast_text = message.text.strip()
    if not broadcast_text:
        await message.answer("Текст рассылки не должен быть пустым.")
        return

    user_ids = await db.get_user_ids()
    delivered = 0
    failed = 0

    for user_id in user_ids:
        try:
            await message.bot.send_message(
                chat_id=user_id,
                text=broadcast_text,
                parse_mode=None,
                reply_markup=main_menu(is_admin=is_admin(config, user_id)),
            )
            delivered += 1
        except (TelegramForbiddenError, TelegramBadRequest):
            failed += 1

    await state.clear()
    await message.answer(
        "Рассылка завершена.\n"
        f"Доставлено: {delivered}\n"
        f"Не доставлено: {failed}",
        reply_markup=admin_menu(),
    )
