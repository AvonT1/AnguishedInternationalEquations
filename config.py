import os

# Безопасная конфигурация Telegram API через переменные окружения
# В Replit: добавьте секреты в разделе 🔒 Secrets

API_ID = int(os.getenv('API_ID', '0'))
API_HASH = os.getenv('API_HASH', '')
BOT_TOKEN = os.getenv('BOT_TOKEN', '')
OWNER_ID = int(os.getenv('OWNER_ID', '0'))

# Проверка наличия всех обязательных переменных
required_vars = ['API_ID', 'API_HASH', 'BOT_TOKEN', 'OWNER_ID']
missing_vars = [var for var in required_vars if not os.getenv(var)]

if missing_vars:
    print("❌ ОШИБКА: Отсутствуют секретные переменные:")
    for var in missing_vars:
        print(f"   - {var}")
    print("\n📝 Добавьте их в разделе 🔒 Secrets в Replit:")
    print("   API_ID - ваш API ID с my.telegram.org")
    print("   API_HASH - ваш API Hash с my.telegram.org")
    print("   BOT_TOKEN - токен от @BotFather")
    print("   OWNER_ID - ваш Telegram User ID")

# Примечание: Для получения данных:
# 1. API_ID и API_HASH: https://my.telegram.org/apps
# 2. BOT_TOKEN: создайте бота через @BotFather  
# 3. OWNER_ID: узнайте через @userinfobot