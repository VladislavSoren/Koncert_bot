import asyncio

import pandas as pd
from aiogram import types
from aiogram.dispatcher import FSMContext

from conf.settings import DB_NAME, USER, PASSWORD, HOST, PORT
from db.tools import create_table, insert_row
from bot.keyboards import create_main_menu
from bot.states import Program_State, stop_states_and_set


async def feedback_choice(message, state: FSMContext):

    # Сбрасываем предыдущее состояние и устанавливаем expected_mode
    task = asyncio.create_task(stop_states_and_set(state, "feedback"))
    await task

    # Отображаем виджеты
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    item1 = types.KeyboardButton("✏️Оставить отзыв и 📍Поставить оценку")
    item2 = types.KeyboardButton("📍Поставить оценку")
    markup.add(item1)
    markup.add(item2)

    await message.bot.send_message(
        message.chat.id, "Выберите один из вариантов", reply_markup=markup
    )


async def feedback_branches(message, state: FSMContext):

    feedback_type = message.text

    async with state.proxy() as user_feedback_dict:
        # Устанавливаем нужный режим ОС (*заполняем review для режима feedback_mark)
        if feedback_type == "✏️Оставить отзыв и 📍Поставить оценку":
            await message.bot.send_message(message.chat.id, "Напишите отзыв!")
            await Program_State.feedback_review_mark.set()

        elif feedback_type == "📍Поставить оценку":
            user_feedback_dict["review"] = "Empty"

            button1 = types.KeyboardButton("1")
            button2 = types.KeyboardButton("2")
            button3 = types.KeyboardButton("3")
            button4 = types.KeyboardButton("4")
            button5 = types.KeyboardButton("5")

            markup = types.ReplyKeyboardMarkup(resize_keyboard=True).row(
                button1, button2, button3, button4, button5
            )
            await message.bot.send_message(
                message.chat.id, "Выберите оценку от 1 до 5", reply_markup=markup
            )
            await Program_State.feedback_mark.set()


async def review_reg(message: types.Message, state: FSMContext):

    review_from_user = message.text
    review_from_user = review_from_user.strip()

    async with state.proxy() as user_feedback_dict:
        user_feedback_dict["review"] = review_from_user

    button1 = types.KeyboardButton("1")
    button2 = types.KeyboardButton("2")
    button3 = types.KeyboardButton("3")
    button4 = types.KeyboardButton("4")
    button5 = types.KeyboardButton("5")

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True).row(
        button1, button2, button3, button4, button5
    )

    await message.bot.send_message(
        message.chat.id, "Выберите оценку от 1 до 5", reply_markup=markup
    )

    # Устанавливаем режим регистрации оценки
    await Program_State.feedback_mark.set()


async def mark_reg_and_fill_db(message: types.Message, state: FSMContext):

    mark = message.text
    mark = mark.strip()

    await message.bot.send_message(message.chat.id, mark)

    async with state.proxy() as user_feedback_dict:
        user_id = str(message.from_user.id)
        review = user_feedback_dict["review"]
        rating = mark
        feedback_time = str(message.date)

        try:
            feedbacks = pd.DataFrame(
                data=None,
                columns=[
                    "user_id",
                    "review",
                    "rating",
                    "feedback_time",
                ],
            )

            create_table(
                DB_NAME, "feedbacks_bot", feedbacks, USER, PASSWORD, HOST, PORT
            )
        except:
            pass

        new_review_row = (user_id, review, rating, feedback_time)
        insert_row(DB_NAME, "feedbacks_bot", USER, PASSWORD, HOST, PORT, new_review_row)

        # Збрасывает все состояния
        await state.reset_state()
        await state.finish()

        markup = create_main_menu()
        await message.bot.send_message(
            message.chat.id, "Спасибо за отзыв!", reply_markup=markup
        )
