from html import unescape
from html.parser import HTMLParser

from bot.formatting import format_search_results


def event(**updates):
    result = {
        "names": "Концерт",
        "dates_day_mon": "02.12",
        "times_events": "19:00",
        "places": "Концертный зал",
        "urls_payments": "https://example.test/tickets",
    }
    result.update(updates)
    return result


def render(events):
    return format_search_results(
        events, clean_place=lambda value: " ".join((value or "").split())
    )


class LinksParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == "a":
            self.links.append(dict(attrs)["href"])


def test_event_values_cannot_create_html_tags_or_break_link_attribute():
    url = 'https://example.test/tickets?title="Rock"&page=1'
    output = render(
        [
            event(
                names="Рок <Live> & Jazz",
                dates_day_mon="<дата>",
                times_events="<вечер>",
                places="Зал <Сцена> & Бар",
                urls_payments=url,
            )
        ]
    )
    parser = LinksParser()
    parser.feed(output)
    assert parser.tags == ["a"]
    assert parser.links == [url]
    assert "Рок <Live> & Jazz" in unescape(output)
    assert "&lt;дата&gt;" in output
    assert "&lt;вечер&gt;" in output
    assert "Зал &lt;Сцена&gt; &amp; Бар" in output


def test_empty_results_and_events_without_links_have_readable_fallback():
    assert render([]) == "Подходящих мероприятий не найдено"
    assert render([event(urls_payments=None)]) == "Подходящих мероприятий не найдено"


def test_missing_metadata_has_fallbacks():
    output = render(
        [event(names=None, dates_day_mon=None, times_events=None, places=None)]
    )
    assert "Без названия" in output
    assert output.count("не указано") == 3


def test_five_visible_events_limit_applies_after_missing_links_are_skipped():
    output = render(
        [
            event(names="Без ссылки", urls_payments=None),
            *(event(names=f"Концерт {index}") for index in range(6)),
        ]
    )
    assert output.count("🎭") == 5
    assert "Концерт 4" in output
    assert "Концерт 5" not in output
    assert "Без ссылки" not in output


def test_title_is_truncated_before_html_escaping():
    output = render([event(names="<" * 110)])
    title = unescape(output.splitlines()[0][2:])
    assert title == "<" * 97 + "..."
