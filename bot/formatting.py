"""Формирование HTML-ответа без обращения к Telegram, БД и модели."""

from collections.abc import Callable, Iterable
from html import escape


def format_search_results(
    events: Iterable[dict], *, clean_place: Callable[[str], str]
) -> str:
    formatted_events = []
    for event in events:
        if not event["urls_payments"]:
            continue
        event_name = event["names"] or "Без названия"
        if len(event_name) > 100:
            event_name = event_name[:97] + "..."
        date_info = escape(event["dates_day_mon"] or "не указано")
        time_info = escape(event["times_events"] or "не указано")
        place_info = escape(clean_place(event["places"]) or "не указано")
        payment_url = escape(event["urls_payments"], quote=True)
        formatted_events.append(
            f"🎭 {escape(event_name)}\n"
            f"📅 {date_info} | ⏰ {time_info}\n"
            f"📍 Место: {place_info}\n"
            f'🔗 Ссылка: <a href="{payment_url}">перейти</a>'
        )
        if len(formatted_events) >= 5:
            break
    return ("\n" + "-" * 40 + "\n").join(
        formatted_events
    ) or "Подходящих мероприятий не найдено"
