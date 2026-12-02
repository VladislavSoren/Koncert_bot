from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup


class Program_State(StatesGroup):
    expected_mode = State()  # Режим обратной связи
    afish_mode = State()
    calendar_mode = State()
    feedback = State()  # Режим обратной связи (общий)
    feedback_review_mark = State()  # Режим фиксации отзыва
    feedback_mark = State()  # Режим фиксации оценки


async def stop_states_and_set(state: FSMContext, name_state_to_set="No"):
    # Збрасывает все состояния
    await state.reset_state()
    await state.finish()

    if name_state_to_set == "expected_mode":
        await Program_State.expected_mode.set()
    if name_state_to_set == "afish_mode":
        await Program_State.afish_mode.set()
    if name_state_to_set == "calendar_mode":
        await Program_State.calendar_mode.set()
    if name_state_to_set == "feedback":
        await Program_State.feedback.set()
    if name_state_to_set == "feedback_review_mark":
        await Program_State.feedback_review_mark.set()
    if name_state_to_set == "feedback_mark":
        await Program_State.feedback_mark.set()

    return "Ready"
