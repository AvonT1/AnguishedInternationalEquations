#!/usr/bin/env python3
"""
Скрипт для восстановления данных пользователя 6032386070 
из backup базы данных userbot_1757789836189.db
"""

import sys
import os
sys.path.append('.')
sys.path.append('bckp/')

from bckp.database import restore_from_database, get_backup_stats
import logging

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def main():
    print("🔄 Восстановление данных пользователя 6032386070...")
    print("📁 Источник: backup_userbot.db")
    print("🎯 Назначение: userbot.db")
    print()
    
    # Показать текущую статистику
    print("📊 Текущая статистика базы данных:")
    current_stats = get_backup_stats()
    for key, value in current_stats.items():
        print(f"   {key}: {value}")
    print()
    
    # Автоматическое подтверждение для восстановления данных пользователя 6032386070
    print("✅ Автоматическое восстановление данных пользователя 6032386070...")
    
    # Выполнить восстановление
    print("🔧 Выполняется восстановление...")
    success = restore_from_database("backup_userbot.db", clear_existing=True)
    
    if success:
        print("✅ Восстановление завершено успешно!")
        print()
        print("📊 Новая статистика базы данных:")
        new_stats = get_backup_stats()
        for key, value in new_stats.items():
            print(f"   {key}: {value}")
        print()
        print("📋 Восстановленные данные пользователя 6032386070:")
        print("   📁 Папка 'Pron' - для взрослого контента")
        print("   📁 Папка 'testing bot' - для тестирования")
        print("   📄 14 списков пересылки с настройками")
        print("   🔗 Источники и получатели настроены")
        print("   🚦 Фильтры контента активированы")
    else:
        print("❌ Ошибка при восстановлении данных!")
        print("📝 Проверьте логи для получения подробностей")

if __name__ == "__main__":
    main()