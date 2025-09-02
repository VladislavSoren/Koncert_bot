FROM python:3.10.6-slim-bullseye

# Установка Python-зависимостей
WORKDIR /app
COPY ./db_checker/requirements.txt ./db_checker/requirements.txt
RUN pip install --no-cache-dir -r ./db_checker/requirements.txt

# Устанавливаем адаптер для отладки
RUN pip install debugpy
