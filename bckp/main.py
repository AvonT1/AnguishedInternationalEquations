import asyncio
import logging
from pyrogram import Client, idle
from config import API_ID, API_HASH, BOT_TOKEN
from database import init_db
from handlers.bot_handlers import register_bot_handlers
from handlers.userbot_handlers import \
    register_userbot_handlers

# Настройка логирования
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')


async def main():
    """
    Главная функция для инициализации и запуска бота и юзербота.
    """
    # Инициализация базы данных
    init_db()

    # Создаем два клиента: один для бота, другой для userbot'а
    # Имя сессии для userbot'а (например, 'my_account') будет использоваться
    # для создания файла my_account.session
    userbot = Client("my_account", api_id=API_ID,
                     api_hash=API_HASH)

    # Имя сессии для бота не так важно, так как он использует токен
    bot = Client("bot_session", api_id=API_ID,
                 api_hash=API_HASH, bot_token=BOT_TOKEN)

    # Передаем инстанс userbot в функцию регистрации обработчиков бота
    register_bot_handlers(bot, userbot)
    register_userbot_handlers(userbot, bot)

    # Запускаем оба клиента
    await userbot.start()
    logging.info("Userbot запущен.")

    await bot.start()
    logging.info("Управляющий бот запущен.")

    # Ожидаем завершения работы (например, по Ctrl+C)
    await idle()

    # Корректно останавливаем клиентов
    await userbot.stop()
    await bot.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Боты остановлены.")
