import logging
from datetime import datetime
from zoneinfo import ZoneInfo 


def moscow_time(*args):
    return datetime.now(tz=ZoneInfo("Europe/Moscow")).timetuple()

# Параметры логирования
logging.basicConfig(filename="logs_parser.log",
                    filemode="w",
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    level=logging.INFO)

logging.Formatter.converter = moscow_time  # Устанавливаем московское время для timestamp
logger_parser = logging.getLogger(__name__)
