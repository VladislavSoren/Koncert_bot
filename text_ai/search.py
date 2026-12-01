"""Семантическая выдача без зависимости от Telegram, БД и облачного SDK."""

from math import fsum, isfinite, sqrt
from typing import Callable, Iterable, Sequence


def _vector(values: Sequence[float] | None) -> tuple[float, ...] | None:
    if values is None:
        return None
    try:
        vector = tuple(float(value) for value in values)
    except (TypeError, ValueError):
        return None
    if not vector or not all(isfinite(value) for value in vector):
        return None
    norm = sqrt(fsum(value * value for value in vector))
    if not isfinite(norm) or norm == 0:
        return None
    return tuple(value / norm for value in vector)


def search_events(
    query: str,
    events: Iterable,
    embed_query: Callable[[str], Sequence[float]],
    *, limit: int = 10,
) -> list[dict]:
    if not query.strip() or limit <= 0:
        return []
    candidates = []
    for event in events:
        embedding = _vector(event.api_embeddings)
        if embedding is not None:
            candidates.append((event, embedding))
    if not candidates:
        return []

    query_vector = _vector(embed_query(query))
    if query_vector is None:
        raise ValueError("Модель вернула некорректный вектор запроса")
    scored = [
        (fsum(a * b for a, b in zip(query_vector, vector)), event)
        for event, vector in candidates if len(vector) == len(query_vector)
    ]
    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        {field: getattr(event, field) for field in (
            "names", "dates_day_mon", "times_events", "places", "urls_payments"
        )}
        for _, event in scored[:limit]
    ]
