SHELL := /bin/bash

.PHONY: install_python create_env sync_all clean_env init_env run_service run_parsers

DOCKER_COMPOSE_MAIN = docker-compose.yml
ENV_FILE ?= ./conf/container.env
DOCKER_COMPOSE_MAIN_CMD = docker compose -f $(DOCKER_COMPOSE_MAIN) --env-file ${ENV_FILE}
VENV_DIR = .venv

# Путь к интерпретатору в виртуальном окружении
VENV_PYTHON = $(VENV_DIR)/bin/python
VENV_PIP = $(VENV_DIR)/bin/pip


# Установка Python и необходимых пакетов
install_python:
	sudo apt update
	sudo apt install -y python3.10 python3.10-venv python3.10-distutils python3.10-dev

# Подготовить виртуальное окружение
create_env: clean_env install_python
	@echo "🔹 Создаём виртуальное окружение..."
	python3.10 -m venv $(VENV_DIR) --without-pip || \
		(python3.10 -m venv $(VENV_DIR) --without-pip && true)
	@echo "🔹 Устанавливаем pip вручную..."
	@if [ ! -f "$(VENV_PYTHON)" ]; then \
		echo "❌ Ошибка: виртуальное окружение не создано"; \
		exit 1; \
	fi
	@curl https://bootstrap.pypa.io/get-pip.py -o /tmp/get-pip.py || \
		wget https://bootstrap.pypa.io/get-pip.py -O /tmp/get-pip.py
	$(VENV_PYTHON) /tmp/get-pip.py --quiet
	@rm -f /tmp/get-pip.py
	@echo "✅ Виртуальное окружение и pip установлены."

# Установить зависимости через poetry
sync_all: create_env
	@echo "🔹 Устанавливаем зависимости через poetry..."
	@if ! command -v poetry &> /dev/null; then \
		echo "⚠️ poetry не установлен. Устанавливаем..."; \
		$(VENV_PIP) install --quiet poetry; \
	fi
	$(VENV_PYTHON) -m poetry install --no-root --only main --no-ansi

# Очистка
clean_env:
	@echo "🔸 Удаляем виртуальное окружение..."
	@rm -rf $(VENV_DIR)

# Полная инициализация
init_env: clean_env create_env sync_all
	@echo "✅ Локальное окружение готово к работе!"


# Запуск сервиса
run_service:
	$(DOCKER_COMPOSE_MAIN_CMD) up app -d --build

# Запуск базы
run_db:
	$(DOCKER_COMPOSE_MAIN_CMD) up pg -d

# Запуск парсеров
run_parsers:
	$(DOCKER_COMPOSE_MAIN_CMD) up parsers -d --build

run_parsers_debug:
	$(DOCKER_COMPOSE_MAIN_CMD) up parsers_debug -d --build

run_app_debug:
	$(DOCKER_COMPOSE_MAIN_CMD) up app_debug -d --build


# Запуск проверки базы
run_db_checker:
	$(DOCKER_COMPOSE_MAIN_CMD) up db_checker -d --build

run_db_checker_debug:
	$(DOCKER_COMPOSE_MAIN_CMD) up db_checker_debug -d --build


# Команды остановки
stop_all:
	@echo "Остановка всех контейнеров..."
	@docker ps -q | xargs docker stop
	@echo "Все контейнеры остановлены."

stop_all_and_remove:
	@echo "Остановка и удаление всех контейнеров..."
	@docker ps -aq | xargs docker stop
	@docker ps -aq | xargs docker rm
	@echo "Все контейнеры удалены."


# Служебные
show_general_size_info:
	docker system df -v

show_containers_size:
	docker container ls -a -s --format "table {{.Names}}\t{{.Size}}"

show_images_size:
	docker image ls --format "table {{.Repository}}\t{{.Size}}"

show_dangling_images:
	docker images -f dangling=true

delete_dangling_images:
	docker image prune -f

# Поддержка help и т.п.
%:
	@:


PYTHON ?= python3
.PHONY: test check

test:
	$(PYTHON) -m pytest --confcutdir=tests/unit tests/unit -q

check: test
	$(PYTHON) -m compileall -q bot text_ai utils music_events_bot.py
