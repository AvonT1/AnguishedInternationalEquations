import sqlite3
import logging


def init_db():
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS list_folders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    )
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS forwarding_lists (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        description TEXT,
        folder_id INTEGER REFERENCES list_folders(id) ON DELETE SET NULL,
        notifications_enabled INTEGER DEFAULT 1 NOT NULL
    )
    ''')

    try:
        cursor.execute(
            "ALTER TABLE forwarding_lists ADD COLUMN folder_id INTEGER REFERENCES list_folders(id) ON DELETE SET NULL")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute(
            "ALTER TABLE forwarding_lists ADD COLUMN notifications_enabled INTEGER DEFAULT 1 NOT NULL")
    except sqlite3.OperationalError:
        pass

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS list_sources (
        list_id INTEGER,
        source_chat_id INTEGER,
        source_chat_title TEXT,
        FOREIGN KEY(list_id) REFERENCES forwarding_lists(id) ON DELETE CASCADE,
        PRIMARY KEY (list_id, source_chat_id)
    )
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS list_destinations (
        list_id INTEGER,
        destination_chat_id INTEGER,
        FOREIGN KEY(list_id) REFERENCES forwarding_lists(id) ON DELETE CASCADE,
        PRIMARY KEY (list_id, destination_chat_id)
    )
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS content_filters (
        list_id INTEGER,
        content_type TEXT NOT NULL,
        FOREIGN KEY(list_id) REFERENCES forwarding_lists(id) ON DELETE CASCADE,
        PRIMARY KEY (list_id, content_type)
    )
    ''')

    conn.commit()
    conn.close()
    logging.info("База данных инициализирована.")


# --- Функции для папок ---
def create_folder(name):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO list_folders (name) VALUES (?)",
            (name,))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_all_folders():
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name FROM list_folders ORDER BY name")
    folders = cursor.fetchall()
    conn.close()
    return folders


def rename_folder(folder_id, new_name):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE list_folders SET name = ? WHERE id = ?",
            (new_name, folder_id))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def delete_folder(folder_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE forwarding_lists SET folder_id = NULL WHERE folder_id = ?",
        (folder_id,))
    cursor.execute("DELETE FROM list_folders WHERE id = ?",
                   (folder_id,))
    conn.commit()
    conn.close()


def get_folder_name(folder_id):
    if not folder_id:
        return None
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name FROM list_folders WHERE id = ?",
        (folder_id,))
    name = cursor.fetchone()
    conn.close()
    return name[0] if name else "Неизвестная папка"


# --- Функции для списков ---
def create_list(name, folder_id=None):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO forwarding_lists (name, folder_id) VALUES (?, ?)",
            (name, folder_id))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_lists_in_folder(folder_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, description FROM forwarding_lists WHERE folder_id = ? ORDER BY name",
        (folder_id,))
    lists = cursor.fetchall()
    conn.close()
    return lists


def get_uncategorized_lists():
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, description FROM forwarding_lists WHERE folder_id IS NULL ORDER BY name")
    lists = cursor.fetchall()
    conn.close()
    return lists


def move_list_to_folder(list_id, folder_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE forwarding_lists SET folder_id = ? WHERE id = ?",
        (folder_id, list_id))
    conn.commit()
    conn.close()


def rename_list(list_id, new_name):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE forwarding_lists SET name = ? WHERE id = ?",
            (new_name, list_id))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def update_list_description(list_id, description):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE forwarding_lists SET description = ? WHERE id = ?",
        (description, list_id))
    conn.commit()
    conn.close()


def delete_list(list_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM forwarding_lists WHERE id = ?",
        (list_id,))
    conn.commit()
    conn.close()


def get_list_details(list_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name, folder_id, notifications_enabled FROM forwarding_lists WHERE id = ?",
        (list_id,))
    details = cursor.fetchone()
    conn.close()
    return details


# --- Функции для источников ---
def add_source_to_list(list_id, chat_id, chat_title):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR IGNORE INTO list_sources (list_id, source_chat_id, source_chat_title) VALUES (?, ?, ?)",
        (list_id, chat_id, chat_title))
    conn.commit()
    conn.close()


def remove_source_from_list(list_id, chat_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM list_sources WHERE list_id = ? AND source_chat_id = ?",
        (list_id, chat_id))
    conn.commit()
    conn.close()


def get_sources_for_list(list_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT source_chat_id, source_chat_title FROM list_sources WHERE list_id = ?",
        (list_id,))
    sources = cursor.fetchall()
    conn.close()
    return sources


# --- Функции для получателей ---
def add_destination_to_list(list_id, chat_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR IGNORE INTO list_destinations (list_id, destination_chat_id) VALUES (?, ?)",
        (list_id, chat_id))
    conn.commit()
    conn.close()


def remove_destination_from_list(list_id, chat_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM list_destinations WHERE list_id = ? AND destination_chat_id = ?",
        (list_id, chat_id))
    conn.commit()
    conn.close()


def get_destinations_for_list(list_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT destination_chat_id FROM list_destinations WHERE list_id = ?",
        (list_id,))
    destinations = [row[0] for row in cursor.fetchall()]
    conn.close()
    return destinations


# --- Функции для фильтров и уведомлений ---
def toggle_list_filter(list_id, content_type):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT content_type FROM content_filters WHERE list_id = ? AND content_type = ?",
        (list_id, content_type))
    exists = cursor.fetchone()
    if exists:
        cursor.execute(
            "DELETE FROM content_filters WHERE list_id = ? AND content_type = ?",
            (list_id, content_type))
    else:
        cursor.execute(
            "INSERT INTO content_filters (list_id, content_type) VALUES (?, ?)",
            (list_id, content_type))
    conn.commit()
    conn.close()


def get_list_filters(list_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT content_type FROM content_filters WHERE list_id = ?",
        (list_id,))
    filters = {row[0] for row in cursor.fetchall()}
    conn.close()
    return filters


def toggle_list_notifications(list_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE forwarding_lists SET notifications_enabled = NOT notifications_enabled WHERE id = ?",
        (list_id,))
    conn.commit()
    conn.close()


def get_list_notification_status(list_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT notifications_enabled FROM forwarding_lists WHERE id = ?",
        (list_id,))
    status = cursor.fetchone()
    conn.close()
    return status[
        0] if status else True  # По умолчанию уведомления включены


# --- Функции для логики юзербота ---
def get_lists_for_source(source_chat_id):
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute("""
        SELECT l.id, l.name
        FROM forwarding_lists l
        JOIN list_sources ls ON l.id = ls.list_id
        WHERE ls.source_chat_id = ?
    """, (source_chat_id,))
    lists = cursor.fetchall()
    conn.close()
    return lists




# --- Функции для backup/restore ---
def create_backup_json(backup_file_path="backup_data.json"):
    """Создает JSON backup всех данных базы"""
    import json
    
    backup_data = {
        "folders": [],
        "lists": [],
        "sources": [],
        "destinations": [],
        "filters": []
    }
    
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    
    try:
        # Экспорт папок
        cursor.execute("SELECT id, name FROM list_folders ORDER BY id")
        backup_data["folders"] = [{"id": row[0], "name": row[1]} for row in cursor.fetchall()]
        
        # Экспорт списков
        cursor.execute("SELECT id, name, description, folder_id, notifications_enabled FROM forwarding_lists ORDER BY id")
        backup_data["lists"] = [
            {
                "id": row[0], "name": row[1], "description": row[2], 
                "folder_id": row[3], "notifications_enabled": row[4]
            } 
            for row in cursor.fetchall()
        ]
        
        # Экспорт источников
        cursor.execute("SELECT list_id, source_chat_id, source_chat_title FROM list_sources ORDER BY list_id")
        backup_data["sources"] = [
            {"list_id": row[0], "source_chat_id": row[1], "source_chat_title": row[2]} 
            for row in cursor.fetchall()
        ]
        
        # Экспорт получателей
        cursor.execute("SELECT list_id, destination_chat_id FROM list_destinations ORDER BY list_id")
        backup_data["destinations"] = [
            {"list_id": row[0], "destination_chat_id": row[1]} 
            for row in cursor.fetchall()
        ]
        
        # Экспорт фильтров
        cursor.execute("SELECT list_id, content_type FROM content_filters ORDER BY list_id")
        backup_data["filters"] = [
            {"list_id": row[0], "content_type": row[1]} 
            for row in cursor.fetchall()
        ]
        
        # Запись в файл
        with open(backup_file_path, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, ensure_ascii=False, indent=2)
        
        logging.info(f"Backup создан: {backup_file_path}")
        return True
        
    except Exception as e:
        logging.error(f"Ошибка создания backup: {e}")
        return False
    finally:
        conn.close()


def restore_from_database(source_db_path, clear_existing=False):
    """Восстанавливает данные из другой SQLite базы данных"""
    import os
    
    if not os.path.exists(source_db_path):
        logging.error(f"База данных не найдена: {source_db_path}")
        return False
    
    source_conn = None
    target_conn = None
    try:
        # Подключение к исходной базе
        source_conn = sqlite3.connect(source_db_path)
        source_cursor = source_conn.cursor()
        
        # Подключение к целевой базе
        target_conn = sqlite3.connect('userbot.db')
        target_cursor = target_conn.cursor()
        
        if clear_existing:
            # Очистка существующих данных
            target_cursor.execute("DELETE FROM content_filters")
            target_cursor.execute("DELETE FROM list_destinations")
            target_cursor.execute("DELETE FROM list_sources")
            target_cursor.execute("DELETE FROM forwarding_lists")
            target_cursor.execute("DELETE FROM list_folders")
            logging.info("Существующие данные очищены")
        
        # Копирование папок
        source_cursor.execute("SELECT id, name FROM list_folders ORDER BY id")
        folders = source_cursor.fetchall()
        for folder in folders:
            target_cursor.execute(
                "INSERT OR IGNORE INTO list_folders (id, name) VALUES (?, ?)",
                folder
            )
        
        # Копирование списков
        source_cursor.execute("SELECT id, name, description, folder_id, notifications_enabled FROM forwarding_lists ORDER BY id")
        lists = source_cursor.fetchall()
        for lst in lists:
            target_cursor.execute(
                "INSERT OR IGNORE INTO forwarding_lists (id, name, description, folder_id, notifications_enabled) VALUES (?, ?, ?, ?, ?)",
                lst
            )
        
        # Копирование источников
        source_cursor.execute("SELECT list_id, source_chat_id, source_chat_title FROM list_sources ORDER BY list_id")
        sources = source_cursor.fetchall()
        for source in sources:
            target_cursor.execute(
                "INSERT OR IGNORE INTO list_sources (list_id, source_chat_id, source_chat_title) VALUES (?, ?, ?)",
                source
            )
        
        # Копирование получателей
        source_cursor.execute("SELECT list_id, destination_chat_id FROM list_destinations ORDER BY list_id")
        destinations = source_cursor.fetchall()
        for dest in destinations:
            target_cursor.execute(
                "INSERT OR IGNORE INTO list_destinations (list_id, destination_chat_id) VALUES (?, ?)",
                dest
            )
        
        # Копирование фильтров
        source_cursor.execute("SELECT list_id, content_type FROM content_filters ORDER BY list_id")
        filters = source_cursor.fetchall()
        for filter_item in filters:
            target_cursor.execute(
                "INSERT OR IGNORE INTO content_filters (list_id, content_type) VALUES (?, ?)",
                filter_item
            )
        
        target_conn.commit()
        logging.info(f"Данные восстановлены из базы: {source_db_path}")
        return True
        
    except Exception as e:
        logging.error(f"Ошибка восстановления из базы данных: {e}")
        return False
    finally:
        source_conn.close()
        target_conn.close()


def get_backup_stats():
    """Возвращает статистику данных в базе для отображения в backup"""
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    
    stats = {}
    try:
        cursor.execute("SELECT COUNT(*) FROM list_folders")
        stats["folders"] = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM forwarding_lists")
        stats["lists"] = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM list_sources")
        stats["sources"] = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM list_destinations")
        stats["destinations"] = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM content_filters")
        stats["filters"] = cursor.fetchone()[0]
        
    except Exception as e:
        logging.error(f"Ошибка получения статистики backup: {e}")
    finally:
        conn.close()
    
    return stats



def get_lists_not_in_folder(exclude_folder_id):
    """Получает все списки, которые не находятся в указанной папке"""
    conn = sqlite3.connect('userbot.db')
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, description FROM forwarding_lists WHERE folder_id IS NULL OR folder_id != ? ORDER BY name",
        (exclude_folder_id,))
    lists = cursor.fetchall()
    conn.close()
    return lists

