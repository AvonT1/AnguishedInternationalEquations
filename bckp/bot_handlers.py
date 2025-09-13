from pyrogram import Client, filters
from pyrogram.handlers import MessageHandler, \
    CallbackQueryHandler
from pyrogram.types import Message, CallbackQuery, \
    InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.enums import ChatType
from pyrogram.errors import UserNotParticipant, \
    ChannelPrivate, PeerIdInvalid, FloodWait
from pyrogram.raw import functions
from pyrogram.raw.types import DialogFilter
from functools import partial
from config import OWNER_ID
from bckp.database import *
from bckp.keyboards import *
import logging
import asyncio

# --- Глобальные переменные и кэши ---
dialogs_cache = []
folders_cache = []
user_states = {}
user_search_cache = {}
owner_filter = filters.user(OWNER_ID)


# --- Вспомогательные функции ---

def get_display_name(chat):
    """Получает лучшее имя для любого типа чата."""
    name = chat.title or chat.first_name
    if chat.last_name:
        name = f"{name} {chat.last_name}"
    if chat.username and chat.type in [ChatType.BOT,
                                       ChatType.PRIVATE]:
        name = f"{name} (@{chat.username})" if name else f"@{chat.username}"
    return name or "Без имени"


async def get_path(list_id=None, folder_id=None):
    """Создает строку навигации (хлебные крошки)."""
    path_parts = ["🗂️ Списки"]
    if folder_id:
        folder_name = get_folder_name(folder_id)
        if folder_name:
            path_parts.append(f"📁 {folder_name}")
    if list_id:
        list_details = get_list_details(list_id)
        if list_details:
            list_name, list_folder_id, _ = list_details
            if list_folder_id and list_folder_id != folder_id:
                folder_name = get_folder_name(
                    list_folder_id)
                if folder_name:
                    path_parts.insert(1, f"📁 {folder_name}")
            path_parts.append(f"📄 {list_name}")
    return " / ".join(path_parts)


async def get_all_dialogs(userbot: Client,
                          force_refresh=False):
    """Кэширует все диалоги userbot'а, исключая личные чаты с пользователями."""
    global dialogs_cache
    if dialogs_cache and not force_refresh:
        return dialogs_cache

    dialogs_cache = []
    async for dialog in userbot.get_dialogs():
        chat = dialog.chat
        if chat.type == ChatType.PRIVATE and not getattr(
                chat, 'is_bot', False):
            continue
        dialogs_cache.append(
            {'id': chat.id, 'title': get_display_name(chat),
                'type': chat.type})
    dialogs_cache.sort(key=lambda x: x['title'].lower())
    return dialogs_cache


async def get_userbot_folders(userbot: Client,
                              force_refresh=False):
    """Кэширует папки (фильтры диалогов) userbot'а."""
    global folders_cache
    if folders_cache and not force_refresh:
        return folders_cache

    folders_cache = []
    try:
        folder_data = await userbot.invoke(
            functions.messages.GetDialogFilters())
        for f in folder_data:
            if isinstance(f, DialogFilter):
                chat_ids = []
                for p in f.include_peers:
                    if hasattr(p, 'channel_id'):
                        chat_ids.append(
                            int(f"-100{p.channel_id}"))
                    elif hasattr(p, 'chat_id'):
                        chat_ids.append(-p.chat_id)
                    elif hasattr(p, 'user_id'):
                        chat_ids.append(p.user_id)

                folders_cache.append(
                    {'id': f.id, 'title': f.title,
                        'chat_ids': chat_ids})
    except Exception as e:
        logging.error(
            f"Не удалось получить папки userbot'а: {e}")

    return folders_cache


# --- Функции обновления представлений (UI) ---

async def show_main_lists_view(client: Client, chat_id: int,
                               message_id: int):
    """Обновляет сообщение, отображая главное меню списков."""
    path = await get_path()
    await client.edit_message_text(chat_id, message_id,
        f"{path}\n\nВыберите папку или список.",
        reply_markup=lists_and_folders_keyboard(
            get_all_folders(), get_uncategorized_lists()))


async def show_folder_view(client: Client, chat_id: int,
                           message_id: int, folder_id: int):
    """Обновляет сообщение, отображая содержимое папки."""
    path = await get_path(folder_id=folder_id)
    await client.edit_message_text(chat_id, message_id,
        f"{path}\n\nСписки в этой папке:",
        reply_markup=folder_view_keyboard(folder_id,
                                          get_folder_name(
                                              folder_id),
                                          get_lists_in_folder(
                                              folder_id)))


async def show_list_config_view(client: Client,
                                chat_id: int,
                                message_id: int,
                                list_id: int):
    """Обновляет сообщение, отображая настройки списка."""
    path = await get_path(list_id=list_id)
    list_details = get_list_details(list_id)
    await client.edit_message_text(chat_id, message_id,
        f"{path}\n\nНастройте список.",
        reply_markup=list_config_keyboard(list_id,
                                          list_details))


async def show_destinations_config_view(client: Client,
                                        chat_id: int,
                                        message_id: int,
                                        list_id: int,
                                        userbot: Client):
    """Обновляет сообщение, отображая настройки получателей."""
    path = await get_path(list_id=list_id)
    dests = []
    for i in get_destinations_for_list(list_id):
        try:
            dests.append((i, get_display_name(
                await userbot.get_chat(i))))
        except Exception:
            dests.append((i, f"Недоступный чат ID: {i}"))
    await client.edit_message_text(chat_id, message_id,
        f"{path}\n\nНастройка получателей:",
        reply_markup=destinations_config_keyboard(list_id,
                                                  dests))


# --- Основные обработчики ---

async def start_command(client: Client, message: Message):
    """Обработчик команды /start."""
    global dialogs_cache, folders_cache, user_search_cache
    dialogs_cache, folders_cache, user_search_cache = [], [], {}
    await message.reply(
        "👋 Привет! Я ваш бот для управления списками пересылки.",
        reply_markup=main_menu_keyboard())


async def callback_query_handler(client: Client,
                                 callback_query: CallbackQuery,
                                 userbot: Client):
    """Главный обработчик всех нажатий на инлайн-кнопки."""
    data = callback_query.data
    user_id = callback_query.from_user.id
    message = callback_query.message

    if data == "noop":
        await callback_query.answer()
        return

    await callback_query.answer()

    parts = data.split(':')
    action = parts[0]

    if action == "cancel_input":
        state_key = str(user_id)
        if state_key in user_states:
            original_message_id = int(
                user_states[state_key].split(':')[-1])
            user_states.pop(state_key)
            await callback_query.answer(
                "Действие отменено.")

            original_callback_data = ":".join(parts[1:])
            # Create a mock message object to pass the correct ID
            mock_message = Message(id=original_message_id,
                                   chat=message.chat)
            callback_query.message = mock_message
            callback_query.data = original_callback_data
            return await callback_query_handler(client,
                                                callback_query,
                                                userbot)
        else:
            await callback_query.answer(
                "Нет активного действия для отмены.")

    # --- Главное меню и списки ---
    if action == "main_menu":
        await message.edit_text("Главное меню:",
                                reply_markup=main_menu_keyboard())
    elif action == "manage_lists_root":
        await show_main_lists_view(client, message.chat.id,
                                   message.id)

    # --- Папки ---
    elif action == "view_folder":
        folder_id = int(parts[1])
        await show_folder_view(client, message.chat.id,
                               message.id, folder_id)
    elif action == "add_existing_list_start":
        folder_id = int(parts[1])
        from bckp.database import get_lists_not_in_folder
        available_lists = get_lists_not_in_folder(folder_id)
        
        if not available_lists:
            await callback_query.answer("Нет доступных списков для добавления", show_alert=True)
            return
            
        keyboard = []
        for list_id, list_name, description in available_lists:
            display_name = f"📄 {list_name}"
            if description:
                display_name += f" ({description[:30]}...)" if len(description) > 30 else f" ({description})"
            keyboard.append([InlineKeyboardButton(
                display_name,
                callback_data=f"move_list_to:{list_id}:{folder_id}"
            )])
        
        keyboard.append([InlineKeyboardButton(
            "🔙 Назад", 
            callback_data=f"view_folder:{folder_id}"
        )])
        
        await message.edit_text(
            f"Выберите список для добавления в папку:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    elif action in ["create_folder_start",
                    "rename_folder_start",
                    "create_list_start",
                    "rename_list_start", "edit_desc_start",
                    "add_by_link_start", "search_start"]:
        await handle_user_input_start(message, user_id,
                                      action, parts)

    elif action == "delete_folder_start":
        folder_id = int(parts[1])
        await message.edit_text(
            "Вы уверены? Списки из папки будут перемещены в корень.",
            reply_markup=confirm_delete_keyboard('folder',
                                                 folder_id,
                                                 f"view_folder:{folder_id}"))

    # --- Списки ---
    elif action == "config_list":
        list_id = int(parts[1])
        await show_list_config_view(client, message.chat.id,
                                    message.id, list_id)
    elif action == "delete_list_start":
        list_id = int(parts[1])
        await message.edit_text("Вы уверены?",
            reply_markup=confirm_delete_keyboard('list',
                                                 list_id,
                                                 f"config_list:{list_id}"))

    # --- Удаление (обработчик подтверждения) ---
    elif action == "delete" and parts[2] == "confirm":
        item_type, item_id = parts[1], int(parts[3])
        if item_type == 'folder':
            delete_folder(item_id)
            await callback_query.answer("Папка удалена.",
                                        show_alert=True)
            await show_main_lists_view(client,
                                       message.chat.id,
                                       message.id)
        elif item_type == 'list':
            delete_list(item_id)
            await callback_query.answer("Список удален.",
                                        show_alert=True)
            await show_main_lists_view(client,
                                       message.chat.id,
                                       message.id)
        elif item_type == 'dest_tg':
            list_id = int(parts[4])
            try:
                await userbot.leave_chat(item_id,
                                         delete=True)
                await callback_query.answer(
                    "Аккаунт покинул канал.",
                    show_alert=True)
            except Exception as e:
                logging.warning(
                    f"Не удалось покинуть чат {item_id}: {e}")
            remove_destination_from_list(list_id, item_id)
            await show_destinations_config_view(client,
                                                message.chat.id,
                                                message.id,
                                                list_id,
                                                userbot)

    # --- Перемещение списка ---
    elif action == "move_list_start":
        list_id = int(parts[1])
        folders = get_all_folders()
        await message.edit_text(
            "Выберите папку для перемещения:",
            reply_markup=move_list_keyboard(list_id,
                                            folders))
    elif action == "move_list_to":
        list_id, folder_id = int(parts[1]), int(parts[2])
        move_list_to_folder(list_id,
                            folder_id if folder_id != 0 else None)
        await callback_query.answer("Список перемещен.",
                                    show_alert=True)
        await show_main_lists_view(client, message.chat.id,
                                   message.id)

    # --- Настройка источников/получателей ---
    elif action in ["add_sources_start", "add_dest_start"]:
        list_id = int(parts[1])
        target = 'src' if 'sources' in action else 'dest'
        await show_grouping_options(client, message.chat.id,
                                    message.id, userbot,
                                    list_id, target,
                                    'all_chats_list')

    elif action in ["chats", "search_results"]:
        await handle_chat_pagination(client, message,
                                     userbot, action, parts)

    elif action == "toggle":
        try:
            target = parts[1]
            list_id = int(parts[2])
            chat_id = int(parts[3])
            page = int(parts[4])
        except (IndexError, ValueError):
            logging.error(
                f"Could not parse toggle callback: {data}")
            return

        await toggle_chat_in_list(userbot, callback_query,
                                  list_id, chat_id, target)

        if len(parts) > 5 and parts[5] != "search":
            context_type, context_id = parts[5], parts[6]
            await refresh_paginated_view(client, message,
                                         userbot, list_id,
                                         context_type,
                                         context_id, page,
                                         target)
        else:
            await refresh_search_results_view(client,
                                              message,
                                              userbot,
                                              list_id,
                                              target, page)


    # --- Просмотр и удаление источников ---
    elif action == "view_list_page":
        _, list_id, target, page = parts
        await display_list_page_for_viewing(client, message,
                                            userbot,
                                            int(list_id),
                                            target,
                                            int(page))
    elif action == "delete_source_view":
        try:
            list_id = int(parts[1])
            source_id = int(parts[2])
            page = int(parts[3]) if len(parts) > 3 else 0
        except (IndexError, ValueError):
            logging.error(f"Could not parse delete_source_view callback: {data}")
            return
        remove_source_from_list(list_id, source_id)
        await callback_query.answer(
            "Источник удален из списка.", show_alert=True)
        items_left = get_sources_for_list(list_id)
        if page > 0 and len(items_left) % 5 == 0:
            page -= 1
        await display_list_page_for_viewing(client, message,
                                            userbot,
                                            list_id, 'src',
                                            page)

    # --- Настройка получателей ---
    elif action == "config_dests":
        list_id = int(parts[1])
        await show_destinations_config_view(client,
                                            message.chat.id,
                                            message.id,
                                            list_id,
                                            userbot)
    elif action == "delete_dest_tg_start":
        list_id, dest_id = int(parts[1]), int(parts[2])
        await message.edit_text(
            "Вы уверены, что хотите удалить и покинуть этот канал?",
            reply_markup=confirm_delete_keyboard('dest_tg',
                                                 dest_id,
                                                 f"config_dests:{list_id}",
                                                 list_id=list_id))

    # --- Фильтры и Уведомления ---
    elif action == "config_filters":
        list_id = int(parts[1])
        path = await get_path(list_id=list_id)
        await message.edit_text(
            f"{path}\n\nВыберите типы данных для пересылки.",
            reply_markup=content_filters_keyboard(list_id,
                                                  get_list_filters(
                                                      list_id)))
    elif action == "toggle_filter":
        list_id, content_type = int(parts[1]), parts[2]
        toggle_list_filter(list_id, content_type)
        await message.edit_reply_markup(
            reply_markup=content_filters_keyboard(list_id,
                                                  get_list_filters(
                                                      list_id)))

    elif action == "toggle_notifications":
        list_id = int(parts[1])
        toggle_list_notifications(list_id)
        await callback_query.answer(
            "Настройки уведомлений обновлены.")
        list_details = get_list_details(list_id)
        await message.edit_reply_markup(
            reply_markup=list_config_keyboard(list_id,
                                              list_details))


async def message_handler(client: Client, message: Message,
                          userbot: Client):
    """Обрабатывает текстовые сообщения от пользователя для состояний."""
    user_id = message.from_user.id
    state_key = str(user_id)
    state = user_states.get(state_key)
    text = message.text.strip()
    if not state or not text:
        return

    parts = state.split(':')
    action = parts[0]

    bot_message_id = int(parts[-1])
    await message.delete()

    if action == "waiting_for_folder_name":
        if create_folder(text):
            user_states.pop(state_key, None)
            await show_main_lists_view(client,
                                       message.chat.id,
                                       bot_message_id)
        else:
            await client.edit_message_text(message.chat.id,
                bot_message_id,
                "❌ Папка с таким именем уже существует.\n\nВведите другое название:",
                reply_markup=cancel_keyboard(
                    "manage_lists_root"))
    elif action == "renaming_folder":
        folder_id = int(parts[1])
        if rename_folder(folder_id, text):
            user_states.pop(state_key, None)
            await show_folder_view(client, message.chat.id,
                                   bot_message_id,
                                   folder_id)
        else:
            await client.edit_message_text(message.chat.id,
                bot_message_id,
                "❌ Папка с таким именем уже существует.\n\nВведите другое название:",
                reply_markup=cancel_keyboard(
                    f"view_folder:{folder_id}"))
    elif action == "waiting_for_list_name":
        folder_id = int(parts[1])
        folder_id_db = folder_id if folder_id != 0 else None
        if create_list(text, folder_id_db):
            user_states.pop(state_key, None)
            if folder_id_db:
                await show_folder_view(client,
                                       message.chat.id,
                                       bot_message_id,
                                       folder_id)
            else:
                await show_main_lists_view(client,
                                           message.chat.id,
                                           bot_message_id)
        else:
            back_cb = "manage_lists_root" if folder_id == 0 else f"view_folder:{folder_id}"
            await client.edit_message_text(message.chat.id,
                bot_message_id,
                "❌ Список с таким именем уже существует.\n\nВведите другое название:",
                reply_markup=cancel_keyboard(back_cb))
    elif action == "renaming_list":
        list_id = int(parts[1])
        if rename_list(list_id, text):
            user_states.pop(state_key, None)
            await show_list_config_view(client,
                                        message.chat.id,
                                        bot_message_id,
                                        list_id)
        else:
            await client.edit_message_text(message.chat.id,
                bot_message_id,
                "❌ Список с таким именем уже существует.\n\nВведите другое название:",
                reply_markup=cancel_keyboard(
                    f"config_list:{list_id}"))
    elif action == "editing_desc":
        list_id = int(parts[1])
        update_list_description(list_id, text)
        user_states.pop(state_key, None)
        await show_list_config_view(client, message.chat.id,
                                    bot_message_id, list_id)

    elif action == "waiting_for_search_query":
        user_states.pop(state_key, None)
        target, list_id = parts[1], int(parts[2])
        search_status_msg = await client.send_message(
            user_id, "⏳ Выполняю поиск...")
        all_chats = await get_all_dialogs(userbot,
                                          force_refresh=True)
        search_results = [chat for chat in all_chats if
                          text.lower() in chat[
                              'title'].lower()]
        user_search_cache[str(user_id)] = search_results
        await search_status_msg.delete()

        await show_grouping_options(client, message.chat.id,
                                    bot_message_id, userbot,
                                    list_id, target,
                                    'all_chats_list')

        if not search_results:
            await client.send_message(user_id,
                                      "По вашему запросу ничего не найдено.")
        else:
            await refresh_search_results_view(client,
                                              message,
                                              userbot,
                                              list_id,
                                              target, 0,
                                              is_new_search=True)

    elif action == "waiting_for_link":
        user_states.pop(state_key, None)
        target, list_id = parts[1], int(parts[2])
        try:
            chat = await userbot.get_chat(text)
            await toggle_chat_in_list(userbot, None,
                                      list_id, chat.id,
                                      target, chat)
            temp_msg = await client.send_message(
                message.chat.id,
                f"✅ Чат «{get_display_name(chat)}» успешно обработан.")
            await asyncio.sleep(2)
            await temp_msg.delete()
        except Exception as e:
            temp_msg = await client.send_message(
                message.chat.id,
                f"❌ Не удалось найти чат. Ошибка: {e}")
            await asyncio.sleep(2)
            await temp_msg.delete()

        await show_grouping_options(client, message.chat.id,
                                    bot_message_id, userbot,
                                    list_id, target,
                                    'all_chats_list')


async def handle_user_input_start(message, user_id, action,
                                  parts):
    """Начинает процесс ввода данных пользователем и сохраняет ID сообщения для редактирования."""
    state, text, back_cb = None, None, None
    base_state = ""

    if action == "create_folder_start":
        base_state = "waiting_for_folder_name"
        text, back_cb = "Введите название для новой папки:", "manage_lists_root"
    elif action == "rename_folder_start":
        base_state = f"renaming_folder:{parts[1]}"
        text, back_cb = "Введите новое название для папки:", f"view_folder:{parts[1]}"
    elif action == "create_list_start":
        base_state = f"waiting_for_list_name:{parts[1]}"
        text, back_cb = "Введите название для нового списка:", "manage_lists_root" if \
        parts[1] == '0' else f"view_folder:{parts[1]}"
    elif action == "rename_list_start":
        base_state = f"renaming_list:{parts[1]}"
        text, back_cb = "Введите новое имя для списка:", f"config_list:{parts[1]}"
    elif action == "edit_desc_start":
        base_state = f"editing_desc:{parts[1]}"
        text, back_cb = "Введите новое описание для списка:", f"config_list:{parts[1]}"
    elif action == "add_by_link_start":
        base_state = f"waiting_for_link:{parts[1]}:{parts[2]}"
        text, back_cb = "Отправьте @username, ссылку или ID чата:", f"add_{'sources' if parts[1] == 'src' else 'dest'}_start:{parts[2]}"
    elif action == "search_start":
        base_state = f"waiting_for_search_query:{parts[1]}:{parts[2]}"
        text, back_cb = "Введите часть или полное название для поиска:", f"chats:{parts[1]}:all:{parts[2]}:all:0"

    if base_state and text and back_cb:
        user_states[
            str(user_id)] = f"{base_state}:{message.id}"
        await message.edit_text(text,
                                reply_markup=cancel_keyboard(
                                    back_cb))


async def handle_chat_pagination(client, message, userbot,
                                 action, parts):
    if action == "chats":
        target, context_type, list_id = parts[1], parts[
            2], int(parts[3])
        if context_type in ['folder_list', 'type_list',
                            'all_chats_list']:
            return await show_grouping_options(client,
                                               message.chat.id,
                                               message.id,
                                               userbot,
                                               list_id,
                                               target,
                                               context_type)
        context_id = parts[4]
        page = int(parts[5])
        await refresh_paginated_view(client, message,
                                     userbot, list_id,
                                     context_type,
                                     context_id, page,
                                     target)
    else:  # search_results
        target, list_id, page = parts[1], int(
            parts[2]), int(parts[3])
        await refresh_search_results_view(client, message,
                                          userbot, list_id,
                                          target, page)


async def toggle_chat_in_list(userbot, callback_query,
                              list_id, chat_id, target,
                              chat_obj=None):
    items_in_list = {i[0] for i in (get_sources_for_list(
        list_id) if target == 'src' else [(d, '') for d in
                                          get_destinations_for_list(
                                              list_id)])}
    action_text = ""
    if chat_id in items_in_list:
        (
            remove_source_from_list if target == 'src' else remove_destination_from_list)(
            list_id, chat_id)
        action_text = "удален"
    else:
        try:
            chat = chat_obj or await userbot.get_chat(
                chat_id)
            if target == 'src':
                add_source_to_list(list_id, chat.id,
                                   get_display_name(chat))
            else:
                add_destination_to_list(list_id, chat.id)
            action_text = "добавлен"
        except (ChannelPrivate, PeerIdInvalid):
            if callback_query:
                await callback_query.answer(
                    "❌ Не удалось получить информацию. Добавляйте приватные каналы по ссылке.",
                    show_alert=True)
            return
        except Exception as e:
            if callback_query:
                await callback_query.answer(
                    f"❌ Ошибка: {e}", show_alert=True)
            return
    if callback_query:
        await callback_query.answer(f"Чат {action_text}",
                                    show_alert=False)


async def display_list_page_for_viewing(client, message,
                                        userbot, list_id,
                                        target, page):
    items = get_sources_for_list(list_id)
    if not items:
        await message.edit_text(
            "В этом списке нет источников.",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🔙 Назад к списку",
                                       callback_data=f"config_list:{list_id}")]]))
        return
    path = await get_path(list_id=list_id)
    total_pages = (len(items) + 4) // 5
    await message.edit_text(
        f"{path}\n\nПросмотр источников (Стр. {page + 1}/{total_pages}):",
        reply_markup=view_source_page_keyboard(list_id,
                                               target, page,
                                               len(items),
                                               items[
                                                   page * 5:(
                                                                        page + 1) * 5]))


async def refresh_search_results_view(client, message,
                                      userbot, list_id,
                                      target, page,
                                      is_new_search=False):
    user_id = message.chat.id if is_new_search else message.from_user.id
    search_results = user_search_cache.get(str(user_id), [])
    if not search_results:
        if not is_new_search:
            await show_grouping_options(client,
                                        message.chat.id,
                                        message.id, userbot,
                                        list_id, target,
                                        'all_chats_list')
        return

    target_items = {i[0] for i in (get_sources_for_list(
        list_id) if target == 'src' else [(d, '') for d in
                                          get_destinations_for_list(
                                              list_id)])}
    for chat in search_results:
        chat['is_in_list'] = chat['id'] in target_items
    path = await get_path(list_id=list_id)
    text = f"{path}\n\nРезультаты поиска ({len(search_results)}):\nВыберите чаты для добавления/удаления."
    keyboard = paginated_chats_keyboard(list_id,
                                        search_results,
                                        page, {}, target,
                                        search_mode=True)

    try:
        if is_new_search:
            await client.send_message(user_id, text,
                                      reply_markup=keyboard)
        else:
            await message.edit_text(text,
                                    reply_markup=keyboard)
    except Exception as e:
        logging.error(f"Error refreshing search view: {e}")


async def refresh_paginated_view(client, message, userbot,
                                 list_id, context_type,
                                 context_id, page, target):
    await message.edit_text("⏳ Загружаю и фильтрую чаты...")
    all_chats = await get_all_dialogs(userbot)
    filtered_chats = []

    if context_type == 'all':
        filtered_chats = all_chats
    elif context_type == 'type':
        type_map = {'channel': ChatType.CHANNEL,
                    'group': ChatType.GROUP,
                    'bot': ChatType.BOT}
        chat_type_to_filter = type_map.get(context_id)
        if chat_type_to_filter:
            filtered_chats = [c for c in all_chats if c[
                'type'] == chat_type_to_filter]
    elif context_type == 'folder':
        userbot_folders = await get_userbot_folders(userbot)
        folder_chat_ids = next(
            (f['chat_ids'] for f in userbot_folders if
             f['id'] == int(context_id)), [])
        filtered_chats = [c for c in all_chats if
                          c['id'] in folder_chat_ids]

    if not filtered_chats and context_type != 'all':
        await message.edit_text(
            "В этой категории нет чатов.",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🔙 Назад",
                                       callback_data=f"add_{'sources' if target == 'src' else 'dest'}_start:{list_id}")]]))
        return

    target_items = {i[0] for i in (get_sources_for_list(
        list_id) if target == 'src' else [(d, '') for d in
                                          get_destinations_for_list(
                                              list_id)])}
    for chat in filtered_chats:
        chat['is_in_list'] = chat['id'] in target_items
    path = await get_path(list_id=list_id)
    await message.edit_text(
        f"{path}\n\nВыберите чаты для добавления/удаления.",
        reply_markup=paginated_chats_keyboard(list_id,
                                              filtered_chats,
                                              page, {
                                                  'type': context_type,
                                                  'id': context_id},
                                              target))


async def show_grouping_options(client, chat_id, message_id,
                                userbot, list_id, target,
                                group_type):
    path = await get_path(list_id=list_id)
    text = f"{path}\n\nВыберите "
    keyboard = []

    if group_type == "all_chats_list":
        text += "способ добавления:"
        keyboard = grouping_keyboard(list_id,
                                     target).inline_keyboard
    elif group_type == "type_list":
        text += "тип чата:"
        keyboard.extend([[InlineKeyboardButton("📢 Каналы",
                                               callback_data=f"chats:{target}:type:{list_id}:channel:0")],
            [InlineKeyboardButton("👥 Группы",
                                  callback_data=f"chats:{target}:type:{list_id}:group:0")],
            [InlineKeyboardButton("🤖 Боты",
                                  callback_data=f"chats:{target}:type:{list_id}:bot:0")]])
        keyboard.append([InlineKeyboardButton("🔙 Назад",
                                              callback_data=f"add_{'sources' if target == 'src' else 'dest'}_start:{list_id}")])
    elif group_type == "folder_list":
        text += "папку:"
        userbot_folders = await get_userbot_folders(userbot,
                                                    force_refresh=True)
        if not userbot_folders:
            text = "У вашего аккаунта нет папок с чатами."
        else:
            for folder in userbot_folders:
                keyboard.append([InlineKeyboardButton(
                    f"📁 {folder['title']}",
                    callback_data=f"chats:{target}:folder:{list_id}:{folder['id']}:0")])
        keyboard.append([InlineKeyboardButton("🔙 Назад",
                                              callback_data=f"add_{'sources' if target == 'src' else 'dest'}_start:{list_id}")])

    await client.edit_message_text(chat_id, message_id,
                                   text,
                                   reply_markup=InlineKeyboardMarkup(
                                       keyboard))


def register_bot_handlers(bot: Client, userbot: Client):
    """Регистрирует все обработчики для управляющего бота."""
    bot.add_handler(MessageHandler(start_command,
                                   filters.command(
                                       "start") & owner_filter))
    bot.add_handler(CallbackQueryHandler(
        partial(callback_query_handler, userbot=userbot),
        owner_filter))
    bot.add_handler(MessageHandler(
        partial(message_handler, userbot=userbot),
        filters.text & ~filters.command(
            "start") & owner_filter))

