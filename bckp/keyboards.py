from pyrogram.types import InlineKeyboardMarkup, \
    InlineKeyboardButton


# --- Основные меню ---

def main_menu_keyboard():
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("🗂️ Управление списками",
                               callback_data="manage_lists_root")]])


def lists_and_folders_keyboard(folders,
                               uncategorized_lists):
    keyboard = []
    for folder_id, folder_name in folders:
        keyboard.append(
            [InlineKeyboardButton(f"📁 {folder_name}",
                                  callback_data=f"view_folder:{folder_id}")])

    for list_id, name, description in uncategorized_lists:
        display_text = f"📄 {name}"
        if description:
            display_text += f" - {description[:30]}..."
        keyboard.append([InlineKeyboardButton(display_text,
                                              callback_data=f"config_list:{list_id}")])

    keyboard.append([InlineKeyboardButton("➕ Список",
                                          callback_data="create_list_start:0"),
                     InlineKeyboardButton("📂 Папка",
                                          callback_data="create_folder_start")])
    keyboard.append([InlineKeyboardButton("🔙 Главное меню",
                                          callback_data="main_menu")])
    return InlineKeyboardMarkup(keyboard)


def folder_view_keyboard(folder_id, folder_name,
                         lists_in_folder):
    keyboard = []
    for list_id, name, description in lists_in_folder:
        display_text = f"📄 {name}"
        if description:
            display_text += f" - {description[:30]}..."
        keyboard.append([InlineKeyboardButton(display_text,
                                              callback_data=f"config_list:{list_id}")])

    action_buttons = [InlineKeyboardButton("➕ Новый список",
                                           callback_data=f"create_list_start:{folder_id}"),
                      InlineKeyboardButton(
                          "📥 Добавить существующий",
                          callback_data=f"add_existing_list_start:{folder_id}")]
    keyboard.append(action_buttons)

    management_buttons = [InlineKeyboardButton("✏️",
                                               callback_data=f"rename_folder_start:{folder_id}"),
                          InlineKeyboardButton("🗑️",
                                               callback_data=f"delete_folder_start:{folder_id}")]
    keyboard.append(management_buttons)

    keyboard.append([InlineKeyboardButton("🔙 Все списки",
                                          callback_data="manage_lists_root")])
    return InlineKeyboardMarkup(keyboard)


def list_config_keyboard(list_id, list_details):
    """
    Создает клавиатуру настроек списка.
    `list_details` - кортеж (name, folder_id, notifications_enabled)
    """
    notifications_enabled = list_details[2]
    notif_text = "🔔 Уведомления: Вкл" if notifications_enabled else "🔕 Уведомления: Выкл"

    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📥 Источники", callback_data=f"add_sources_start:{list_id}"),
         InlineKeyboardButton("📤 Получатели", callback_data=f"config_dests:{list_id}")],
        [InlineKeyboardButton("👁️ Посмотреть источники", callback_data=f"view_list_page:{list_id}:src:0")],
        [InlineKeyboardButton("🚦 Фильтры", callback_data=f"config_filters:{list_id}"),
         InlineKeyboardButton(notif_text, callback_data=f"toggle_notifications:{list_id}")],
        [InlineKeyboardButton("✏️ Имя", callback_data=f"rename_list_start:{list_id}"),
         InlineKeyboardButton("💬 Описание", callback_data=f"edit_desc_start:{list_id}")],
        [InlineKeyboardButton("↪️ Переместить", callback_data=f"move_list_start:{list_id}"),
         InlineKeyboardButton("🗑️ Удалить", callback_data=f"delete_list_start:{list_id}")],
        [InlineKeyboardButton("🔙 К спискам", callback_data="manage_lists_root")]
    ])


# --- Клавиатуры добавления/выбора ---

def grouping_keyboard(list_id, target):
    keyboard = [
        [InlineKeyboardButton("✍️ Добавить по @username/ссылке",
                              callback_data=f"add_by_link_start:{target}:{list_id}")],
        [InlineKeyboardButton("🗂 По папкам",
                              callback_data=f"chats:{target}:folder_list:{list_id}:0")],
        [InlineKeyboardButton("🏷 По типу",
                              callback_data=f"chats:{target}:type_list:{list_id}:0")],
        [InlineKeyboardButton("🔤 Все чаты (А-Я)",
                              callback_data=f"chats:{target}:all:{list_id}:all:0")]]
    back_data = f"config_list:{list_id}" if target == 'src' else f"config_dests:{list_id}"
    keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data=back_data)])
    return InlineKeyboardMarkup(keyboard)


def paginated_chats_keyboard(list_id, chats, page,
                             context_data, target,
                             search_mode=False):
    keyboard = []
    # Кнопка поиска встраивается в меню "Все чаты"
    if not search_mode and context_data.get('type') == 'all':
        keyboard.append(
            [InlineKeyboardButton("🔍 Поиск по названию",
                                  callback_data=f"search_start:{target}:{list_id}")])

    page_size = 10
    start_index = page * page_size
    end_index = start_index + page_size

    if search_mode:
        base_toggle_callback = f"toggle:{target}:{list_id}"
        base_nav_callback = f"search_results:{target}:{list_id}"
        back_callback = f"chats:{target}:all:{list_id}:all:0" # Возврат к полному списку
    else:
        context_type, context_id = context_data['type'], context_data['id']
        base_toggle_callback = f"toggle:{target}:{list_id}"
        base_nav_callback = f"chats:{target}:{context_type}:{list_id}:{context_id}"
        back_callback = f"add_{'sources' if target == 'src' else 'dest'}_start:{list_id}"

    for chat in chats[start_index:end_index]:
        status_icon = "✅" if chat.get("is_in_list") else "➕"
        title = chat['title'][:40]
        callback_data = f"{base_toggle_callback}:{chat['id']}:{page}"
        if not search_mode:
            callback_data += f":{context_type}:{context_id}"
        else:
             callback_data += ":search" # Метка для возврата к поиску
        keyboard.append(
            [InlineKeyboardButton(f"{status_icon} {title}", callback_data=callback_data)])

    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("⬅️",
                                                callback_data=f"{base_nav_callback}:{page - 1}"))
    if end_index < len(chats):
        nav_buttons.append(InlineKeyboardButton("➡️",
                                                callback_data=f"{base_nav_callback}:{page + 1}"))
    if nav_buttons:
        keyboard.append(nav_buttons)

    keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data=back_callback)])
    return InlineKeyboardMarkup(keyboard)


# --- Клавиатуры настройки и удаления ---

def destinations_config_keyboard(list_id, destinations):
    keyboard = []
    if destinations:
        keyboard.append([InlineKeyboardButton(
            "--- Текущие получатели ---",
            callback_data="noop")])
    for dest_id, dest_title in destinations:
        # Кнопка "Удалить" для каждого получателя
        keyboard.append(
            [InlineKeyboardButton(f"• {dest_title}",
                                  url=f"https://t.me/c/{str(dest_id).replace('-100', '')}/1"),
             InlineKeyboardButton("🗑️ Удалить",
                                  callback_data=f"delete_dest_tg_start:{list_id}:{dest_id}")])

    keyboard.append([InlineKeyboardButton(
        "📥 Добавить/Удалить из списка",
        callback_data=f"add_dest_start:{list_id}")])
    keyboard.append([InlineKeyboardButton("🔙 Назад к списку",
                                          callback_data=f"config_list:{list_id}")])
    return InlineKeyboardMarkup(keyboard)


def confirm_delete_keyboard(item_type, item_id, back_location, **kwargs):
    list_id = kwargs.get('list_id')
    confirm_callback = f"delete:{item_type}:confirm:{item_id}"
    if list_id:
        confirm_callback += f":{list_id}"
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("❌ Да, удалить", callback_data=confirm_callback)],
         [InlineKeyboardButton("Отмена", callback_data=back_location)]])


# --- Клавиатуры просмотра ---

def view_source_page_keyboard(list_id, target, page, total_items, page_items):
    keyboard = []
    # Кнопка удаления для каждого источника
    for item_id, item_title in page_items:
        keyboard.append(
            [InlineKeyboardButton(item_title[:40],
                                  url=f"https://t.me/c/{str(item_id).replace('-100', '')}/1"),
             InlineKeyboardButton("🗑️ Удалить из списка",
                                  callback_data=f"delete_source_view:{list_id}:{item_id}:{page}")])

    nav_buttons = []
    page_size = 5
    total_pages = (total_items + page_size - 1) // page_size or 1

    if page > 0:
        nav_buttons.append(InlineKeyboardButton("⬅️",
                                                callback_data=f"view_list_page:{list_id}:{target}:{page - 1}"))
    if total_pages > 1:
        nav_buttons.append(InlineKeyboardButton(f"{page + 1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav_buttons.append(InlineKeyboardButton("➡️",
                                                callback_data=f"view_list_page:{list_id}:{target}:{page + 1}"))
    if nav_buttons:
        keyboard.append(nav_buttons)

    keyboard.append([InlineKeyboardButton("🔙 К списку",
                                          callback_data=f"config_list:{list_id}")])
    return InlineKeyboardMarkup(keyboard)


# --- Прочие клавиатуры ---
def cancel_keyboard(back_callback):
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("✖️ Отмена",
                               callback_data=f"cancel_input:{back_callback}")]])


def move_list_keyboard(list_id, folders):
    keyboard = [[InlineKeyboardButton(f"📁 {name}",
                                      callback_data=f"move_list_to:{list_id}:{folder_id}")]
                for folder_id, name in folders]
    keyboard.append(
        [InlineKeyboardButton("🔼 В корень (без папки)",
                              callback_data=f"move_list_to:{list_id}:0")])
    keyboard.append([InlineKeyboardButton("Отмена",
                                          callback_data=f"config_list:{list_id}")])
    return InlineKeyboardMarkup(keyboard)


def content_filters_keyboard(list_id, active_filters):
    filters_map = {"text": "📝 Текст", "photo": "🖼️ Фото", "video": "🎬 Видео",
                   "document": "📄 Документы", "audio": "🎵 Аудио", "voice": "🎤 Голосовые",
                   "sticker": "😊 Стикеры", "animation": "✨ GIF"}
    keyboard = []
    row = []
    for code, text in filters_map.items():
        status_icon = "✅" if code in active_filters else "☑️"
        row.append(
            InlineKeyboardButton(f"{status_icon} {text}",
                                 callback_data=f"toggle_filter:{list_id}:{code}"))
        if len(row) == 2:
            keyboard.append(row); row = []
    if row: keyboard.append(row)
    keyboard.append([InlineKeyboardButton("🔙 Назад к списку",
                                          callback_data=f"config_list:{list_id}")])
    return InlineKeyboardMarkup(keyboard)
