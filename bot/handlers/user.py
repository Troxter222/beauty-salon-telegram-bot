from aiogram import Bot, F, Router, html
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.config import Config
from bot.database import Database
from bot.keyboards.reply import (
    BTN_ABOUT,
    BTN_BACK_TO_MAIN,
    BTN_CANCEL,
    BTN_FAQ,
    BTN_LEAD,
    BTN_MANAGER,
    BTN_SERVICES,
    BTN_SHARE_CONTACT,
    cancel_keyboard,
    contact_keyboard,
    main_menu,
    services_keyboard,
)
from bot.states import LeadForm
from bot.texts import ABOUT_TEXT, FAQ_TEXT, SERVICES_TEXT, manager_text, start_text


router = Router(name="user")


def is_admin(config: Config, user_id: int) -> bool:
    return user_id in config.admin_ids


async def notify_admins(
    bot: Bot,
    config: Config,
    user_id: int,
    lead_data: dict[str, str],
) -> None:
    if not config.admin_chat_ids:
        return

    username = lead_data.get("username") or "не указан"
    text = (
        "<b>Новая заявка!</b>\n\n"
        f"Имя: {html.quote(lead_data['name'])}\n"
        f"Телефон: {html.quote(lead_data['phone'])}\n"
        f"Услуга: {html.quote(lead_data['service'])}\n"
        f"Удобное время: {html.quote(lead_data['preferred_time'])}\n"
        f"Telegram ID: <code>{user_id}</code>\n"
        f"Username: {html.quote(username)}"
    )

    for chat_id in config.admin_chat_ids:
        try:
            await bot.send_message(chat_id=chat_id, text=text)
        except Exception:
            continue


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    state: FSMContext,
    db: Database,
    config: Config,
) -> None:
    await state.clear()
    await db.upsert_user(message.from_user)
    await message.answer(
        start_text(config.salon_name),
        reply_markup=main_menu(is_admin=is_admin(config, message.from_user.id)),
    )


@router.message(F.text == BTN_BACK_TO_MAIN)
async def back_to_main(message: Message, state: FSMContext, config: Config) -> None:
    await state.clear()
    await message.answer(
        "Главное меню:",
        reply_markup=main_menu(is_admin=is_admin(config, message.from_user.id)),
    )


@router.message(F.text == BTN_CANCEL)
async def cancel_action(message: Message, state: FSMContext, config: Config) -> None:
    current_state = await state.get_state()
    if current_state is None:
        return

    await state.clear()
    await message.answer(
        "Действие отменено.",
        reply_markup=main_menu(is_admin=is_admin(config, message.from_user.id)),
    )


@router.message(F.text == BTN_ABOUT)
async def about_handler(message: Message) -> None:
    await message.answer(ABOUT_TEXT)


@router.message(F.text == BTN_SERVICES)
async def services_handler(message: Message) -> None:
    await message.answer(SERVICES_TEXT)


@router.message(F.text == BTN_FAQ)
async def faq_handler(message: Message) -> None:
    await message.answer(FAQ_TEXT)


@router.message(F.text == BTN_MANAGER)
async def manager_handler(message: Message, config: Config) -> None:
    await message.answer(manager_text(config.manager_contact))


@router.message(F.text == BTN_LEAD)
async def start_lead_form(message: Message, state: FSMContext) -> None:
    await state.set_state(LeadForm.name)
    await message.answer(
        "Как вас зовут?",
        reply_markup=cancel_keyboard(),
    )


@router.message(LeadForm.name, F.text)
async def lead_name_step(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if not name:
        await message.answer("Пожалуйста, введите имя текстом.")
        return

    await state.update_data(name=name)
    await state.set_state(LeadForm.phone)
    await message.answer(
        "Поделитесь номером телефона кнопкой ниже.",
        reply_markup=contact_keyboard(),
    )


@router.message(LeadForm.phone, F.contact)
async def lead_phone_step(
    message: Message,
    state: FSMContext,
    db: Database,
) -> None:
    if message.contact.user_id and message.contact.user_id != message.from_user.id:
        await message.answer(
            "Пожалуйста, отправьте именно свой номер через кнопку ниже.",
            reply_markup=contact_keyboard(),
        )
        return

    phone = message.contact.phone_number
    await state.update_data(phone=phone)
    await db.update_user_phone(message.from_user.id, phone)
    await state.set_state(LeadForm.service)
    await message.answer(
        "Какая услуга вас интересует?",
        reply_markup=services_keyboard(),
    )


@router.message(LeadForm.phone)
async def lead_phone_invalid(message: Message) -> None:
    await message.answer(
        f"Нажмите кнопку «{BTN_SHARE_CONTACT}», чтобы отправить номер телефона.",
        reply_markup=contact_keyboard(),
    )


@router.message(LeadForm.service, F.text)
async def lead_service_step(message: Message, state: FSMContext) -> None:
    service = message.text.strip()
    if not service:
        await message.answer("Напишите услугу или выберите кнопку.")
        return

    await state.update_data(service=service)
    await state.set_state(LeadForm.preferred_time)
    await message.answer(
        "Напишите удобное время для записи.",
        reply_markup=cancel_keyboard(),
    )


@router.message(LeadForm.preferred_time, F.text)
async def lead_time_step(
    message: Message,
    state: FSMContext,
    db: Database,
    bot: Bot,
    config: Config,
) -> None:
    preferred_time = message.text.strip()
    if not preferred_time:
        await message.answer("Пожалуйста, напишите удобное время текстом.")
        return

    await state.update_data(preferred_time=preferred_time)
    data = await state.get_data()
    await db.create_lead(
        tg_id=message.from_user.id,
        name=data["name"],
        phone=data["phone"],
        service=data["service"],
        preferred_time=preferred_time,
    )

    await notify_admins(
        bot=bot,
        config=config,
        user_id=message.from_user.id,
        lead_data={
            "name": data["name"],
            "phone": data["phone"],
            "service": data["service"],
            "preferred_time": preferred_time,
            "username": message.from_user.username or "",
        },
    )

    await state.clear()
    await message.answer(
        "Спасибо! Ваша заявка отправлена. Менеджер скоро свяжется с вами.",
        reply_markup=main_menu(is_admin=is_admin(config, message.from_user.id)),
    )
