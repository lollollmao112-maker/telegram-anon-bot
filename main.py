import json
import os
import telebot
from telebot import types

TOKEN = "8747910180:AAE5legoFluR1IZMi9fz7HJTFrKKUDuxkhk"

bot = telebot.TeleBot(TOKEN)

DATA_FILE = "messages.json"
waiting_for_message = {}


def load_data():
    if not os.path.exists(DATA_FILE):
        return {}

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception:
        return {}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def ensure_user_exists(user_id):
    data = load_data()
    user_id = str(user_id)

    if user_id not in data:
        data[user_id] = {
            "messages": []
        }
        save_data(data)

    return data


def add_message(target_id, text):
    data = ensure_user_exists(target_id)
    target_id = str(target_id)

    data[target_id]["messages"].append({
        "text": text,
        "read": False
    })

    save_data(data)


def get_unread_count(user_id):
    data = ensure_user_exists(user_id)
    user_id = str(user_id)

    return sum(1 for msg in data[user_id]["messages"] if not msg["read"])


def get_total_count(user_id):
    data = ensure_user_exists(user_id)
    user_id = str(user_id)

    return len(data[user_id]["messages"])


def get_next_unread_message(user_id):
    data = ensure_user_exists(user_id)
    user_id = str(user_id)

    for msg in data[user_id]["messages"]:
        if not msg["read"]:
            return msg

    return None


def mark_first_unread_as_read(user_id):
    data = ensure_user_exists(user_id)
    user_id = str(user_id)

    for msg in data[user_id]["messages"]:
        if not msg["read"]:
            msg["read"] = True
            save_data(data)
            return msg

    return None


def get_user_link(user_id):
    username = bot.get_me().username
    return f"https://t.me/{username}?start={user_id}"


def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row("📨 Получить ссылку", "📥 Мои сообщения")
    markup.row("ℹ️ Как работает бот")
    return markup


def after_send_keyboard():
    markup = types.InlineKeyboardMarkup()
    button = types.InlineKeyboardButton(
        "📨 Получить свою анонимную ссылку",
        callback_data="get_link"
    )
    markup.add(button)
    return markup


def read_message_keyboard():
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton(
            "📖 Прочитать сообщение",
            callback_data="read_one"
        )
    )
    markup.add(
        types.InlineKeyboardButton(
            "📨 Получить ссылку",
            callback_data="get_link"
        )
    )
    return markup


def messages_menu_keyboard():
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton(
            "📖 Прочитать сообщение",
            callback_data="read_one"
        )
    )
    markup.add(
        types.InlineKeyboardButton(
            "📨 Получить ссылку",
            callback_data="get_link"
        )
    )
    return markup


def send_welcome(chat_id):
    unread = get_unread_count(chat_id)

    text = (
        "💌 <b>Добро пожаловать в бота анонимных сообщений!</b>\n\n"
        "Здесь ты можешь:\n"
        "• получить свою личную ссылку\n"
        "• принимать анонимные сообщения\n"
        "• читать их внутри бота\n\n"
        f"📩 Сейчас у тебя непрочитанных сообщений: <b>{unread}</b>"
    )

    bot.send_message(
        chat_id,
        text,
        parse_mode="HTML",
        reply_markup=main_menu()
    )


@bot.message_handler(commands=['start'])
def start(message):
    ensure_user_exists(message.chat.id)

    parts = message.text.split(maxsplit=1)

    if len(parts) > 1:
        target_id = parts[1]

        if str(message.chat.id) == str(target_id):
            bot.send_message(
                message.chat.id,
                "❌ Нельзя отправить анонимное сообщение самому себе.",
                reply_markup=main_menu()
            )
            return

        waiting_for_message[message.chat.id] = target_id

        bot.send_message(
            message.chat.id,
            "✍️ <b>Напиши своё анонимное сообщение одним сообщением.</b>\n\n"
            "Оно будет отправлено без твоего имени.",
            parse_mode="HTML",
            reply_markup=types.ReplyKeyboardRemove()
        )
    else:
        send_welcome(message.chat.id)


@bot.message_handler(func=lambda message: message.chat.id in waiting_for_message)
def handle_anonymous_message(message):
    target_id = waiting_for_message[message.chat.id]

    try:
        add_message(target_id, message.text)
        unread_count = get_unread_count(target_id)

        bot.send_message(
            int(target_id),
            "💌 <b>Тебе пришло новое анонимное сообщение!</b>\n\n"
            f"📩 Непрочитанных сообщений: <b>{unread_count}</b>\n\n"
            "Нажми кнопку ниже, чтобы прочитать.",
            parse_mode="HTML",
            reply_markup=read_message_keyboard()
        )

        bot.send_message(
            message.chat.id,
            "✅ <b>Сообщение отправлено анонимно!</b>\n\n"
            "Теперь ты тоже можешь получать анонимные сообщения.",
            parse_mode="HTML",
            reply_markup=after_send_keyboard()
        )

    except Exception:
        bot.send_message(
            message.chat.id,
            "❌ Не удалось отправить сообщение. Попробуй ещё раз позже.",
            reply_markup=main_menu()
        )

    if message.chat.id in waiting_for_message:
        del waiting_for_message[message.chat.id]


@bot.message_handler(func=lambda message: message.text == "📨 Получить ссылку")
def send_link_from_menu(message):
    link = get_user_link(message.chat.id)

    bot.send_message(
        message.chat.id,
        "🔗 <b>Твоя личная ссылка для анонимных сообщений:</b>\n\n"
        f"{link}\n\n"
        "Опубликуй её в сторис, канале или отправь друзьям.",
        parse_mode="HTML",
        reply_markup=main_menu()
    )


@bot.message_handler(func=lambda message: message.text == "📥 Мои сообщения")
def my_messages(message):
    unread = get_unread_count(message.chat.id)
    total = get_total_count(message.chat.id)

    if total == 0:
        bot.send_message(
            message.chat.id,
            "📭 <b>У тебя пока нет сообщений.</b>\n\n"
            "Сначала получи свою ссылку и отправь её друзьям.",
            parse_mode="HTML",
            reply_markup=main_menu()
        )
        return

    bot.send_message(
        message.chat.id,
        "📥 <b>Твои сообщения</b>\n\n"
        f"Всего сообщений: <b>{total}</b>\n"
        f"Непрочитанных: <b>{unread}</b>\n\n"
        "Нажми кнопку ниже, чтобы прочитать следующее сообщение.",
        parse_mode="HTML",
        reply_markup=messages_menu_keyboard()
    )


@bot.message_handler(func=lambda message: message.text == "ℹ️ Как работает бот")
def how_it_works(message):
    bot.send_message(
        message.chat.id,
        "ℹ️ <b>Как работает бот</b>\n\n"
        "1. Нажми «📨 Получить ссылку»\n"
        "2. Отправь свою ссылку друзьям\n"
        "3. Они перейдут по ней и напишут тебе анонимно\n"
        "4. Когда придёт новое сообщение, бот уведомит тебя\n"
        "5. Читай сообщения в разделе «📥 Мои сообщения»",
        parse_mode="HTML",
        reply_markup=main_menu()
    )


@bot.callback_query_handler(func=lambda call: call.data == "get_link")
def send_link_callback(call):
    link = get_user_link(call.message.chat.id)

    bot.send_message(
        call.message.chat.id,
        "🔗 <b>Твоя личная ссылка для анонимных сообщений:</b>\n\n"
        f"{link}\n\n"
        "Опубликуй её и получай анонимные сообщения.",
        parse_mode="HTML",
        reply_markup=main_menu()
    )

    bot.answer_callback_query(call.id, "Ссылка готова")


@bot.callback_query_handler(func=lambda call: call.data == "read_one")
def read_one_message(call):
    unread = get_unread_count(call.message.chat.id)

    if unread == 0:
        bot.send_message(
            call.message.chat.id,
            "📭 <b>Непрочитанных сообщений сейчас нет.</b>",
            parse_mode="HTML",
            reply_markup=main_menu()
        )
        bot.answer_callback_query(call.id, "Нет новых сообщений")
        return

    msg = mark_first_unread_as_read(call.message.chat.id)
    new_unread = get_unread_count(call.message.chat.id)

    bot.send_message(
        call.message.chat.id,
        "💌 <b>Анонимное сообщение:</b>\n\n"
        f"{msg['text']}\n\n"
        f"📩 Осталось непрочитанных: <b>{new_unread}</b>",
        parse_mode="HTML",
        reply_markup=messages_menu_keyboard() if new_unread > 0 else main_menu()
    )

    bot.answer_callback_query(call.id, "Сообщение открыто")


@bot.message_handler(func=lambda message: True)
def fallback(message):
    bot.send_message(
        message.chat.id,
        "Выбери нужную кнопку в меню ниже 👇",
        reply_markup=main_menu()
    )


bot.infinity_polling()
