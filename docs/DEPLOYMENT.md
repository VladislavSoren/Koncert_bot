# Развёртывание и обслуживание

## Конфигурация

`conf/container.ini` содержит настройки приложения, `conf/container.env` - параметры PostgreSQL, ресурсов и портов Docker Compose. Создайте INI-файл из `conf/container_example.ini`, затем заполните значения для своей установки.

| Настройка | Назначение |
| --- | --- |
| `[tg] token` | Токен Telegram-бота |
| `[db] name, user, password, host, port` | Доступ приложения к PostgreSQL, хост в Compose - `pg` |
| `[yandex_cloud] folder_id, auth` | Каталог и ключ доступа к модели эмбеддингов |
| `[parser] break_time_sec` | Пауза между циклами сбора афиши |
| `DB_NAME, DB_USER, DB_PASSWORD` в container.env | Настройки контейнера PostgreSQL, согласованные с INI |
| `DB_PORT_OUT` в container.env | Порт PostgreSQL на компьютере, по умолчанию 5432 на loopback-интерфейсе |

Для другой установки задайте собственные значения доступа и согласуйте их в обоих файлах до первого запуска PostgreSQL. Реальные INI-файлы исключены из Git. Параметры источников афиши читаются из `[parser]`, значения четырёх городов по умолчанию заданы в `conf/settings.py`.

Путь INI задаётся через `RESOURCES_INI_PATH`. Контейнеры используют `./conf/container.ini`, локальное приложение по умолчанию читает `./conf/local.ini`.

## Команды Make

`make` и `make help` показывают справку. Все команды выполняются из корня репозитория.

| Команда | Действие |
| --- | --- |
| `make compose_check` | Проверка конфигурации Compose |
| `make run_db` | Запуск PostgreSQL |
| `make run_service` | Сборка и запуск бота с PostgreSQL и Redis |
| `make run_parsers` | Запуск парсеров |
| `make run_db_checker` | Запуск проверки ссылок |
| `make status` | Состояние контейнеров проекта |
| `make logs` | Последние сообщения и поток логов компонентов |
| `make stop_all` | Остановка контейнеров проекта |
| `make stop_all_and_remove` | Удаление контейнеров и сети с сохранением томов |
| `make show_containers_size` | Размеры контейнеров проекта |
| `make show_images_size` | Образы проекта и их размеры |
| `make show_dangling_images` | Неиспользуемые образы без тегов, относящиеся к проекту |
| `make delete_dangling_images` | Удаление этих образов с фильтром проекта |
| `make show_general_size_info` | Общая статистика занятого Docker места на компьютере |

Настройки Make можно переопределять, например `make status PROJECT_NAME=koncert_staging ENV_FILE=./conf/staging.env`. Применяйте одинаковые параметры к командам запуска и обслуживания одной установки.

## Локальная разработка

Для локального окружения нужен Python 3.10. `make create_env` создаёт `.venv`, `make init_env` устанавливает зависимости приложения через Poetry из lock-файла. `make sync_all` обновляет зависимости существующего окружения. Удаление окружения выполняется отдельной командой `make clean_env`.

```bash
make init_env
cp conf/local_example.ini conf/local.ini
. .venv/bin/activate
python music_events_bot.py
```

До запуска настройте локальный INI, доступ к PostgreSQL и Redis. Адрес Redis задаётся через `REDIS_HOST`, порт через `REDIS_PORT`. Для Redis на текущем компьютере используйте `REDIS_HOST=localhost`. Бот при запуске подготавливает эмбеддинги имеющихся мероприятий, поэтому нужны заполненная база и действующий доступ к Yandex Cloud.

## Отладка

```bash
make run_app_debug
make run_parsers_debug
make run_db_checker_debug
```

Компоненты ожидают подключения debugpy на портах 6789, 5678 и 4567 соответственно. Продуктовый и отладочный экземпляры одного компонента запускайте по очереди. Логи бота находятся в `logs/`, состояние контейнеров показывает `make status`.

## Резервное копирование PostgreSQL

Полный дамп базы можно создать через контейнер PostgreSQL:

```bash
mkdir -p backups
docker compose -p koncert_bot --env-file conf/container.env exec -T pg \
  sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  > backups/koncert.sql
```

Для восстановления в подготовленную пустую базу:

```bash
docker compose -p koncert_bot --env-file conf/container.env exec -T pg \
  sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < backups/koncert.sql
```

Для отдельного переноса CSV в `migrate_data/` находятся `load_users.th` и `load_events.th`. Первый читает `users.csv`, второй - `events.zip`. Перед использованием согласуйте `CONTAINER_NAME` и параметры БД внутри этих скриптов со своей установкой, файлы данных размещайте в `migrate_data/`. Скрипты запускаются из этого каталога.

Файлы дампов и выгрузок содержат данные установки, храните их отдельно от публичного репозитория. При изменении `PROJECT_NAME` укажите соответствующее имя проекта в командах обслуживания.
