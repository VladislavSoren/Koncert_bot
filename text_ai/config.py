# text_ai/config.py
import logging
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

def moscow_time(*args):
    return datetime.now(tz=ZoneInfo("Europe/Moscow")).timetuple()

class TextAILogger:
    def __init__(self):
        self._logger = None
    
    def _ensure_configured(self):
        """Гарантирует что логгер настроен"""
        if self._logger is None:
            self._logger = logging.getLogger('text_ai')
            
            # Очищаем старые handlers
            for handler in self._logger.handlers[:]:
                self._logger.removeHandler(handler)
            
            # Создаем handler
            Path("logs").mkdir(exist_ok=True)
            file_handler = logging.FileHandler(
                'logs/text_ai.log', 
                mode='a', 
                encoding='utf-8'
            )
            
            # Форматтер
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            formatter.converter = moscow_time
            file_handler.setFormatter(formatter)
            
            # Добавляем
            self._logger.addHandler(file_handler)
            self._logger.setLevel(logging.INFO)
            self._logger.propagate = False
    
    def __getattr__(self, name):
        self._ensure_configured()
        return getattr(self._logger, name)

# Создаем экземпляр
logger = TextAILogger()