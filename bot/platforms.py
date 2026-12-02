from db.models import EventsIvanovo, EventsVladimir, EventsYar, EventsKostroma


PLATFORMS_MODELS_DICT = {
    model.__tablename__: model
    for model in (EventsIvanovo, EventsVladimir, EventsYar, EventsKostroma)
}
