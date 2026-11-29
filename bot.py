import os # updateЫ
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.exceptions import TelegramBadRequest

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHANNEL_ID = "@tttsavezone" # Обязательный канал
SECRET_CHANNEL_ID = -1005621822795 # Твой закрытый канал
SECRET_LINK = "https://t.me/+N1qeZX2C-XoxZDVi"

# Тут мы будем хранить ID тех, кто получил доступ
users_with_access = set()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ====== МЕНЮ ======
@dp.message(Command("start"))
async def cmd_start(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="1️⃣ Подписаться", url="https://t.me/tttsavezone")],
        [InlineKeyboardButton(text="2️⃣ Проверить", callback_data="check_sub")]
    ])
    await message.answer("Подпишись на канал и жми «Проверить».", reply_markup=kb)

# ====== ПРОВЕРКА ПРИ СТАРТЕ ======
@dp.callback_query(F.data == "check_sub")
async def check_subscription(callback: CallbackQuery):
    user_id = callback.from_user.id
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        if member.status in ["left", "kicked"]:
            await callback.answer("❌ Ты не подписан!", show_alert=True)
            return
        
        # Запоминаем пользователя и пускаем
        users_with_access.add(user_id)
        await callback.message.edit_text(
            "✅ Ты подписан. Вот ссылка на закрытый канал:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🚀 Войти", url=SECRET_LINK)]
            ])
        )
        await callback.answer()
    except Exception as e:
        await callback.answer("Ошибка. Бот админ в канале?", show_alert=True)
        print(f"Ошибка проверки: {e}")

# ====== ФОНОВАЯ ПРОВЕРКА (КИК ЗА ОТПИСКУ) ======
async def check_loop():
    while True:
        await asyncio.sleep(60) # Проверка раз в минуту
        if not users_with_access:
            continue
            
        print(f"[*] Проверяю {len(users_with_access)} пользователей...")
        for user_id in list(users_with_access):
            try:
                # Проверяем подписку
                member = await bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
                if member.status in ["left", "kicked"]:
                    print(f"[-] Пользователь {user_id} отписался. Кикаю.")
                    # Кикаем из закрытого канала
                    await bot.ban_chat_member(chat_id=SECRET_CHANNEL_ID, user_id=user_id)
                    # Разбаниваем сразу, чтобы мог вернуться, если подпишется заново
                    await bot.unban_chat_member(chat_id=SECRET_CHANNEL_ID, user_id=user_id)
                    users_with_access.remove(user_id)
            except TelegramBadRequest:
                pass # Игнорируем ошибки (например, пользователь сам вышел)
            except Exception as e:
                print(f"Ошибка при кике {user_id}: {e}")

# ====== ЗАПУСК ======
async def main():
    print("БОТ ЗАПУЩЕН! Слежу за подписками.")
    # Запускаем фоновую задачу
    asyncio.create_task(check_loop())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
