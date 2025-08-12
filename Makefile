SHELL := /bin/bash

DOCKER_COMPOSE_MAIN=docker-compose.yml
ENV_FILE ?= ./conf/container.env
DOCKER_COMPOSE_MAIN_CMD=docker compose -f $(DOCKER_COMPOSE_MAIN) --env-file ${ENV_FILE}
VENV_DIR=.venv

create_env:  ## Подготовить виртуальное окружение
	@python3.10 -m venv $(VENV_DIR)

sync_all:  ## Установить все зависимости проекта
	@poetry install --no-root --no-ansi --only main

clean_env: ## Удалить окружение, контейнеры, убрать pre-commit hooks
	@rm -rf $(VENV_DIR)

init_env: clean_env create_env sync_all  ## Подготовить локальное окружение

run_service:
	 ${DOCKER_COMPOSE_MAIN_CMD} up app -d --build

run_parsers:
	 ${DOCKER_COMPOSE_MAIN_CMD} up parsers -d --build

install_python:
	 brew install python@3.10  

%:
	@:
