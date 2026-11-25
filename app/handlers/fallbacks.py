from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

router = Router()


@router.message(F.text)
async def on_unknown_msg(message: Message):
    if message.text == "/cancel":
        await message.answer("Нельзя использовать отмену вне формы")
    elif message.text.startswith("/"):
        await message.answer(
            f"Команда '{message.text}' не найдена\n\nДля вызова инструкций /help"
        )
    else:
        await message.answer(
            "Я не умею общаться. Чего ты от меня хочешь\n\nДля вызова инструкций /help"
        )


@router.message()
@router.callback_query()
async def handle_all(event: Message | CallbackQuery, state: FSMContext):
    current_state = await state.get_state()
    if isinstance(event, CallbackQuery):
        if current_state is not None:
            await event.answer(
                "Сначала заверши текущее действие или введи /cancel", show_alert=True
            )
        else:
            await event.answer("Эта кнопка больше не актуальна", show_alert=True)
        return

    await event.answer("Понятия не имею, что это значит\n\nДля вызова инструкций /help")
