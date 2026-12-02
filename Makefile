SHELL := /bin/bash
.DEFAULT_GOAL := help

# Окружение Python
PYTHON ?= python3.10
VENV_DIR ?= .venv
VENV_PYTHON = $(VENV_DIR)/bin/python
POETRY_VERSION ?= 1.5.1

# Контейнеры проекта
DOCKER ?= docker
PROJECT_NAME ?= koncert_bot
DOCKER_COMPOSE_MAIN ?= docker-compose.yml
ENV_FILE ?= ./conf/container.env
DOCKER_COMPOSE_MAIN_CMD = $(DOCKER) compose -p "$(PROJECT_NAME)" -f "$(DOCKER_COMPOSE_MAIN)" --env-file "$(ENV_FILE)"

.PHONY: help install_python create_env sync_all clean_env init_env test check \
        compose_check run_service run_db run_parsers run_parsers_debug \
        run_app_debug run_db_checker run_db_checker_debug stop_all \
        stop_all_and_remove status logs show_general_size_info \
        show_containers_size show_images_size show_dangling_images \
        delete_dangling_images

# Справка
help:
	@printf '%s\n' \
	  'Окружение: create_env, sync_all, init_env, clean_env' \
	  'Проверки: test, check, compose_check' \
	  'Запуск: run_service, run_db, run_parsers, run_db_checker' \
	  'Отладка: run_app_debug, run_parsers_debug, run_db_checker_debug' \
	  'Управление: status, logs, stop_all, stop_all_and_remove' \
	  'Размеры: show_general_size_info, show_containers_size, show_images_size' \
	  'Образы: show_dangling_images, delete_dangling_images' \
	  'Параметры: PYTHON, VENV_DIR, ENV_FILE, PROJECT_NAME'

# Подготовка локального окружения
install_python:
	sudo apt update
	sudo apt install -y python3.10 python3.10-venv python3.10-dev

create_env:
	$(PYTHON) -m venv "$(VENV_DIR)"

sync_all: create_env
	"$(VENV_PYTHON)" -m pip install "poetry==$(POETRY_VERSION)"
	"$(VENV_PYTHON)" -m poetry install --no-root --only main --no-ansi

init_env: sync_all

clean_env:
	rm -rf -- "$(VENV_DIR)"

# Проверки
test:
	$(PYTHON) -m pytest --confcutdir=tests/unit tests/unit -q

check: test
	$(PYTHON) -m compileall -q bot text_ai utils music_events_bot.py

compose_check:
	$(DOCKER_COMPOSE_MAIN_CMD) config --quiet

# Запуск компонентов
run_service:
	$(DOCKER_COMPOSE_MAIN_CMD) up -d --build app

run_db:
	$(DOCKER_COMPOSE_MAIN_CMD) up -d pg

run_parsers:
	$(DOCKER_COMPOSE_MAIN_CMD) up -d --build parsers

run_db_checker:
	$(DOCKER_COMPOSE_MAIN_CMD) up -d --build db_checker

# Запуск с отладчиком
run_app_debug:
	$(DOCKER_COMPOSE_MAIN_CMD) up -d --build app_debug

run_parsers_debug:
	$(DOCKER_COMPOSE_MAIN_CMD) up -d --build parsers_debug

run_db_checker_debug:
	$(DOCKER_COMPOSE_MAIN_CMD) up -d --build db_checker_debug

# Управление контейнерами проекта, постоянные тома сохраняются
status:
	$(DOCKER_COMPOSE_MAIN_CMD) ps --all

logs:
	$(DOCKER_COMPOSE_MAIN_CMD) logs --tail 100 -f app parsers db_checker

stop_all:
	$(DOCKER_COMPOSE_MAIN_CMD) stop

stop_all_and_remove:
	$(DOCKER_COMPOSE_MAIN_CMD) down --remove-orphans

# Диагностика Docker и очистка неиспользуемых образов проекта
show_general_size_info:
	$(DOCKER) system df -v

show_containers_size:
	$(DOCKER) ps --all --size --filter "label=com.docker.compose.project=$(PROJECT_NAME)" --format "table {{.Names}}\t{{.Size}}"

show_images_size:
	$(DOCKER) image ls --filter "label=com.docker.compose.project=$(PROJECT_NAME)" --format "table {{.Repository}}\t{{.Size}}"

show_dangling_images:
	$(DOCKER) image ls --filter dangling=true --filter "label=com.docker.compose.project=$(PROJECT_NAME)"

delete_dangling_images:
	$(DOCKER) image prune -f --filter "label=com.docker.compose.project=$(PROJECT_NAME)"
