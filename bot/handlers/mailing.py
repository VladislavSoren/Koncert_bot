from aiogram.dispatcher import FSMContext

from calendar_bot import messages
from conf.settings import DB_NAME, USER, PASSWORD, HOST, PORT
from db.models import UsersVladimir
from db.tools import get_table
from utils.users_for_test import my_accounts, others_accounts, lapca
from bot.keyboards import create_main_menu


async def make_mailing_test(message, state: FSMContext):

    users_id_list = my_accounts + others_accounts
    markup = create_main_menu()

    for users_id in users_id_list:
        try:
            await message.bot.send_message(
                chat_id=users_id,
                text=messages.mailing_message,
                reply_markup=markup,
                parse_mode="HTML",
            )
        except:
            pass


async def make_mailing(message, state: FSMContext):

    markup = create_main_menu()

    users_vladimir = get_table(
        DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT
    )
    users_id_list = users_vladimir["user_id"].values

    for users_id in users_id_list:
        try:
            await message.bot.send_message(
                chat_id=users_id,
                text=messages.mailing_message,
                reply_markup=markup,
                parse_mode="HTML",
            )
        except:
            pass


async def make_mailing_lapca(message, state: FSMContext):

    users_id_list = lapca
    # users_id_list = my_accounts
    markup = create_main_menu()

    for users_id in users_id_list:
        try:
            await message.bot.send_message(
                chat_id=users_id,
                text=messages.mailing_message_lapca,
                reply_markup=markup,
                parse_mode="HTML",
            )

            await message.bot.send_message(
                chat_id=users_id,
                text=messages.mailing_message_lapca_tree,
                reply_markup=markup,
                parse_mode="HTML",
            )
        except:
            pass
