#!/bin/bash
# Переходим в рабочую директорию
cd /home/mymoac12/www/mybot/

# Путь к файлу-блокировке
LOCK_FILE="/home/mymoac12/www/mybot/run.lock"

# Проверяем, существует ли файл-блокировка
if [ -f "$LOCK_FILE" ]; then
    echo "Скрипт уже запущен. Выход."
    exit 1
fi

# Создаем файл-блокировку при запуске
touch "$LOCK_FILE"

# Устанавливаем ловушку (trap), чтобы гарантированно удалить файл-блокировку при любом выходе
trap 'rm -f "$LOCK_FILE"; exit' INT TERM EXIT

while true
do
    # Проверяем и убиваем все предыдущие процессы, связанные с ботом
    # Это решает проблему "database is locked"
    pkill -f 'python main.py'

    # Небольшая задержка, чтобы дать процессам время завершиться
    sleep 2

    # Проверяем размер файла nohup.out и очищаем его
    if [ -f "nohup.out" ]; then
        file_size=$(du -m "nohup.out" | awk '{print $1}')
        if [ "$file_size" -ge 5 ]; then
            echo "nohup.out достиг 5 МБ. Очистка файла..."
            > nohup.out
            echo "Файл очищен."
        fi
    fi

    # Запускаем бота и перенаправляем его вывод в nohup.out
    /home/mymoac12/www/mybot/venv/bin/python main.py

    # Если бот снова падает, выводим сообщение и ждём 5 секунд
    echo "Бот упал. Перезапуск через 5 секунд..."
    sleep 5
done
