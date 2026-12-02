# Умная афиша в Telegram

Подбор мероприятий по дате и смыслу запроса. PostgreSQL хранит события и эмбеддинги, Yandex Cloud формирует векторы, Redis кеширует выдачу. Telegram, парсеры, БД и облачный API сохраняются.

Бот сейчас не работает из-за нерентабельности после перехода основной аудитории в ВК. Ниже описан запуск собственной копии, а ссылка на бота сохранена как историческая.

## Проверка кода

```bash
python3.10 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
make check
```

Эти проверки не требуют БД, Redis, Telegram-токена и платного API. Набор запускается на Python 3.10 с исходным aiogram 2.25.1. Он проверяет ранжирование, пропуски эмбеддингов, пустую выдачу, отказ кеша, маршрутизацию сообщений, сценарий отзывов и HTML-форматирование. Сетевые подключения в tests/unit запрещены. Зависимости обработчиков установлены из requirements-test.txt, их импорт проверяется без токенов и подключений. Старые интеграционные тесты в `tests/db`, `tests/parsers` и `tests/text_ai` запускаются отдельно с их зависимостями и тестовым PostgreSQL, весь этот набор в CI не заявлен как проверенный.

## Структура Telegram-приложения

| Модуль | Назначение |
| --- | --- |
| music_events_bot.py | Прежняя точка запуска |
| bot/application.py | Создание Dispatcher, настройка логирования и запуск polling |
| bot/routing.py | Единая регистрация обработчиков с сохранёнными приоритетами |
| bot/handlers/common.py | Основные команды, регистрация пользователя и смена города |
| bot/handlers/search.py | Вызов семантического поиска и запись действий |
| bot/handlers/calendar.py | Календарь, callback и отправка мероприятий |
| bot/handlers/feedback.py | Отзывы и оценки |
| bot/handlers/mailing.py | Существующие сценарии рассылок |
| bot/keyboards.py, bot/states.py | Клавиатуры и прежние имена состояний FSM |
| bot/platforms.py | Соответствие платформ моделям событий |
| bot/formatting.py | Подготовка HTML-ответа с экранированием данных |

Импорт модулей не создаёт экземпляр Bot и не регистрирует глобальный Dispatcher. Фабрика `create_dispatcher` собирает приложение без сетевых обращений, а обработчики используют бота из контекста текущего сообщения. Это позволяет отдельно проверять два экземпляра приложения. Настоящая инициализация эмбеддингов и polling выполняются только при запуске `python music_events_bot.py`.

Порядок обработки сохранён: `/start`, состояния отзывов, точные команды, ключевые слова, общий текстовый поиск. Дополнительно экранируются место, дата и время мероприятия, чтобы они не воспринимались как HTML-теги.

## Работа поиска

- Сравниваются только конечные ненулевые векторы одинаковой размерности
- Пустая выдача возвращает пустой список, обработчик показывает понятное сообщение
- Отказ Redis не останавливает поиск, результат можно получить без кеша
- После сетевой ошибки чтения запись пропускается только для текущего вызова, следующий снова пробует Redis
- Повреждённый JSON пересчитывается и заменяется новым результатом в доступном кеше
- Облачный SDK создаётся только при фактическом запросе эмбеддинга
- Синхронный поиск выполняется вне цикла обработки Telegram через `asyncio.to_thread`

Это семантический поиск, генерация ответов по документам в этот проект не добавлялась. Применяемые модели и предметный сценарий сохранены. Полная миграция исходного aiogram 2 и ML-зависимостей относится к отдельному проходу.

## Развёртывание

Для работы нужны Docker Compose, настройки `conf/local.ini` или файла из `RESOURCES_INI_PATH`, ключи Telegram/Yandex Cloud и доступ к источникам афиши. После настройки используются `make run_service`, `make run_parsers`, `make run_db_checker`. Команды работают только с контейнерами этого проекта. Реальные обращения и рассылки не входят в автоматические тесты.

## Первоначальная документация

### Исходное описание

## Функционал сервиса:
- Предоставление информации о концертах на конкретную дату через интерактивный календарь
- Предоставление информации о самых ожидаемых концертах
- Возможность перейти к покупке билета выбранного мероприятия
- Возможность оставить обратную связь в виде отзыва и оценки

## Платформы:
- Владимир - концерт (https://vladimirkoncert.ru/)
- Центр классической музыки (https://www.vgso.ru/)
- Концертный бар «ЦЕХ» (https://xn----7sbcs7c6af.xn--p1ai/)

## Архитектура:
- БД (PostgresSQL)
- Миграции (alembic)
- Бизнес логика телеграмм бота (aiogram)
- Модуль парсинга платформ (selenium)
- Модуль проверки корректности ссылок в БД (requests)

## Проектная реализация:
- БД (PostgresSQL) поднята в Docker контейнере на продуктовом сервере
- Сервис (TG Bot) поднят в Docker контейнере на продуктовом сервере
- Модуль парсинга поднят в Docker контейнере на продуктовом сервере
- Модуль проверки корректности ссылок поднят в Docker контейнере на продуктовом сервере

## Ссылка на сервис: https://t.me/koncert_calendar_bot

[![Build Stat](https://github.com/VladislavSoren/Koncert_bot/actions/workflows/checks.yml/badge.svg?branch=pytest_github_action)](https://github.com/VladislavSoren/Koncert_bot/actions/workflows/checks.yml)


## Запуск проекта (универсальная часть)
Заменить в директории conf на реальные:
- Скопировать файлы, убрав _example
```bash
cd Koncert_bot/conf
cp container_example.ini container.ini && cp local_example.ini local.ini
``` 

- Добавить токен и другие чувствительные данные, если нужно
```bash
nano container.ini
```

[tg]
token=... (вставляем сюда токен)

- Проверяем добавленный токен
```bash
cat container.ini
```

- При необходимости поменять ограничения ресурсов в [конфиге](conf/container.env) (в нём минимальные требования)

- Устанавливаем make
```bash
sudo apt install -y make
```

- Авторизуемся в докерхаб (чтобы не было ограничений на скачивание образов)
```bash
docker login -u vladislavsoren -p <password>
```

- Перезапускаем докер
```bash
sudo systemctl restart docker
```

- Команда запуска сервиса из корня проекта
```bash
cd ..
make run_service
```

- Проверяем запущенные контейнеры
```bash
docker ps
```


## Запуск проекта на удалённом сервере
- Подключиться к удалённому серверу

1. Склонировать проект на удалённом сервере:
```bash
git clone https://github.com/VladislavSoren/Koncert_bot.git
``` 

1.5 Установка zip
```bash
sudo apt install zip
```

2. Устанавливаем docker
-  Обновление системы и установка зависимостей
```bash
sudo apt update
sudo apt upgrade -y
sudo apt install -y apt-transport-https ca-certificates curl gnupg lsb-release
``` 

- Добавление официального GPG ключа Docker
```bash
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
``` 

- Добавление репозитория Docker
```bash
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
``` 

- Установка Docker Engine
```bash
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
``` 

- Использовать Docker без sudo
```bash
sudo usermod -aG docker $USER
``` 

3. Запуск проекта (универсальная часть)


4. Перенести бэкапы юзеров и событий на удалённый сервер c локального из migrate_data
```bash
cd migrate_data
scp ./users.csv ./events.zip root@<public IP>:/root/Koncert_bot/migrate_data/
``` 
(!) Имя сервера может отличаться

5. Заливаем юзеров в БД (из директории migrate_data)
Выполняем на удалённом сервере:
```bash
cd migrate_data
bash load_users.th
```

6. Заливаем события в БД
```bash
bash load_events_vladimir.th
```

7. Запуск парсера
```bash
cd ..
make run_parsers
```


## БД
Доступна локально по адресу
```localhost:5432```

- Делаем бэкап юзеров (выполнять на удалённом сервере из backups)
```bash
cd backups
bash make_users_backup.th
```

- Делаем бэкап событий (выполнять на удалённом сервере из backups)
```bash
bash make_events_backup.th
```

- Выгружаем бэкапы на локальную машину (выполнять на локальной машине из диры куда нужно скачать бэкапы)
```bash
scp root@85.193.94.174:/root/Koncert_bot/backups/*.{csv,zip} ./
```


## Запуск парсера
- Продуктовй режим
```bash
make run_parsers
```

- Режим дебага
```bash
make run_parsers_debug
```

## Запуск проверки базы
- Продуктовй режим
```bash
make run_db_checker
```

- Режим дебага
```bash
make run_db_checker_debug
```

## Ограничения:
- На удалённом сервере необходим IPv4, т.к. при наличие ТОЛЬКО IPv6:
    * Не все зависимости подтягиваются при сборке образа
    * Не все зависимости проекта подтягиваются
    * TG API работает с IPv6, но могут быть "нюансы" 
