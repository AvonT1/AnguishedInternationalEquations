from pyrogram import Client, filters
from pyrogram.handlers import MessageHandler
from pyrogram.types import Message, InputMediaPhoto, \
    InputMediaVideo, InputMediaAudio, InputMediaDocument
from pyrogram.errors import UserNotParticipant, \
    ChatAdminRequired, PeerIdInvalid
from pyrogram.enums import ChatType
from bckp.database import (
    get_lists_for_source,
    get_destinations_for_list,
    get_list_filters,
    get_list_notification_status
)
import logging

# Определяем все возможные типы контента для случая, когда фильтры не заданы
ALL_CONTENT_TYPES = {"text", "photo", "video", "document",
                     "audio", "voice", "sticker",
                     "animation"}


async def forward_message_handler(client: Client,
                                  message: Message):
    """
    Перехватывает сообщения, определяет их источник, "разбирает" на компоненты
    согласно фильтрам и отправляет разрешенные части с подписью об источнике.
    """
    log_prefix = f"[MSG ID {message.id}]"
    logging.info(
        f"{log_prefix} Получено сообщение в чате '{message.chat.title}' (ID: {message.chat.id}, Type: {message.chat.type})")

    possible_source_ids = {message.chat.id}
    if message.sender_chat:
        possible_source_ids.add(message.sender_chat.id)
    if message.forward_from_chat:
        possible_source_ids.add(
            message.forward_from_chat.id)

    possible_source_ids.discard(None)

    logging.info(
        f"{log_prefix} Собранные возможные ID источников для проверки: {possible_source_ids}")

    relevant_lists = []
    for source_id in possible_source_ids:
        lists_found = get_lists_for_source(source_id)
        if lists_found:
            logging.info(
                f"{log_prefix} ✅ ID {source_id} найден как источник для списков: {lists_found}")
            relevant_lists.extend(lists_found)

    if not relevant_lists:
        logging.info(
            f"{log_prefix} ❕ Чат не является источником ни в одном списке. Пересылка не требуется.")
        return

    relevant_lists = list(
        {t[0]: t for t in relevant_lists}.values())

    # УЛУЧШЕННАЯ ЛОГИКА: Более надежный сбор настроек
    # Формат: {dest_id: {'types': set(), 'notify': False, 'lists': []}}
    destinations_with_settings = {}
    for list_id, list_name in relevant_lists:
        active_filters = get_list_filters(list_id)
        allowed_types = set(
            active_filters) if active_filters else ALL_CONTENT_TYPES
        destinations = get_destinations_for_list(list_id)

        notifications_on_for_this_list = get_list_notification_status(
            list_id)
        logging.info(
            f"{log_prefix} Для списка '{list_name}' (ID: {list_id}) настройка уведомлений в базе: {'ВКЛ' if notifications_on_for_this_list else 'ВЫКЛ'}.")

        if not destinations:
            logging.warning(
                f"{log_prefix} ❕ У списка '{list_name}' (ID: {list_id}) нет получателей. Пропуск.")
            continue

        for dest_id in destinations:
            if dest_id not in destinations_with_settings:
                destinations_with_settings[dest_id] = {
                    'types': set(), 'notify': False, 'lists': []}

            destinations_with_settings[dest_id][
                'types'].update(allowed_types)
            destinations_with_settings[dest_id]['lists'].append(list_name)

            if notifications_on_for_this_list:
                destinations_with_settings[dest_id][
                    'notify'] = True

    # --- Формирование подписи (футера) ---
    source_chat = message.sender_chat or message.forward_from_chat or message.chat
    source_name = source_chat.title or "Без имени"
    message_link = message.link or f"https://t.me/c/{str(source_chat.id).replace('-100', '')}/{message.id}"

    for dest_id, settings in destinations_with_settings.items():
        allowed_types = settings['types']
        notifications_on = settings['notify']
        disable_notification = not notifications_on
        list_names = settings['lists']

        # Формирование персонализированного футера для каждого получателя
        lists_str = ", ".join(list_names)
        footer = f"\n\n📋 Список: {lists_str}\n[Источник]({message_link}): {source_name}"

        log_dest_prefix = f"{log_prefix} -> ID {dest_id}"
        logging.info(
            f"{log_dest_prefix}: Итоговое решение: Уведомления: {'Вкл' if notifications_on else 'Выкл'}. Параметр 'disable_notification' будет: {disable_notification}")

        try:
            base_text = ""
            if "text" in allowed_types:
                base_text = message.text or message.caption or ""

            caption_with_footer = (
                        base_text + footer).strip()
            if len(caption_with_footer) > 1024:
                allowed_len = 1024 - len(footer) - 4
                caption_with_footer = base_text[
                                          :allowed_len] + "..." + footer

            media_group = []
            if message.photo and "photo" in allowed_types: media_group.append(
                InputMediaPhoto(message.photo.file_id))
            if message.video and "video" in allowed_types: media_group.append(
                InputMediaVideo(message.video.file_id))
            if message.document and "document" in allowed_types: media_group.append(
                InputMediaDocument(
                    message.document.file_id))
            if message.audio and "audio" in allowed_types: media_group.append(
                InputMediaAudio(message.audio.file_id))

            content_sent = False

            if len(media_group) >= 1:
                logging.info(
                    f"{log_dest_prefix}: Отправляю медиа.")
                media_group[0].caption = caption_with_footer
                if len(media_group) > 1:
                    await client.send_media_group(dest_id,
                                                  media_group,
                                                  disable_notification=disable_notification)
                else:
                    await message.copy(dest_id,
                                       caption=caption_with_footer,
                                       disable_notification=disable_notification)
                content_sent = True

            elif base_text:
                logging.info(
                    f"{log_dest_prefix}: Отправляю текст.")
                text_with_footer = base_text + footer
                if len(text_with_footer) > 4096:
                    allowed_len = 4096 - len(footer) - 4
                    text_with_footer = base_text[
                                           :allowed_len] + "..." + footer
                await client.send_message(dest_id,
                                          text_with_footer,
                                          disable_web_page_preview=True,
                                          disable_notification=disable_notification)
                content_sent = True

            non_media_content_sent = False
            if message.sticker and "sticker" in allowed_types:
                await client.send_sticker(dest_id,
                                          message.sticker.file_id,
                                          disable_notification=disable_notification)
                non_media_content_sent = True
            if message.voice and "voice" in allowed_types:
                await client.send_voice(dest_id,
                                        message.voice.file_id,
                                        disable_notification=disable_notification)
                non_media_content_sent = True
            if message.animation and "animation" in allowed_types:
                await client.send_animation(dest_id,
                                            message.animation.file_id,
                                            disable_notification=disable_notification)
                non_media_content_sent = True

            if non_media_content_sent and not content_sent:
                await client.send_message(dest_id,
                                          footer.strip(),
                                          disable_web_page_preview=True,
                                          disable_notification=disable_notification)

            logging.info(
                f"{log_dest_prefix}: ✅ Отправка успешно завершена.")

        except (UserNotParticipant, ChatAdminRequired,
                PeerIdInvalid) as e:
            logging.error(
                f"{log_dest_prefix}: ❌ ОШИБКА ПРАВ ДОСТУПА: {e}")
        except Exception as e:
            logging.error(
                f"{log_dest_prefix}: ❌ НЕИЗВЕСТНАЯ ОШИБКА: {e}",
                exc_info=True)


def register_userbot_handlers(userbot: Client,
                              bot: Client = None):
    """Регистрирует обработчики для юзербота."""
    userbot.add_handler(
        MessageHandler(forward_message_handler,
            ~filters.service & (
                        filters.channel | filters.group)))
    logging.info(
        "Юзербот запущен. Отслеживание каналов и групп активно.")
