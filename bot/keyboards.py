from aiogram import types

from conf.settings import IVANOVO, VLADIMIR, YAR, KOSTROMA


def create_main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    item0 = types.KeyboardButton(
        "📅 Календарь",
    )
    item1 = types.KeyboardButton(
        "🔄 Сменить город",
    )
    # item2 = types.KeyboardButton("❤️ Самые ожидаемые концерты", )

    item3 = types.KeyboardButton(
        "🍪 Обратная связь",
    )
    item4 = types.KeyboardButton(
        "🎁 Донат на развитие",
    )

    markup.add(item0)
    markup.add(item1)
    # markup.add(item2)
    markup.add(item3, item4)

    return markup


def change_platform_markup():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    item1 = types.KeyboardButton(IVANOVO)
    item2 = types.KeyboardButton(VLADIMIR)
    item3 = types.KeyboardButton(YAR)
    item4 = types.KeyboardButton(KOSTROMA)
    markup.add(item1, item2)
    markup.add(item3, item4)
    return markup
