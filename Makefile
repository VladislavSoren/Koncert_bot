SHELL := /bin/bash

DOCKER_COMPOSE_MAIN=docker-compose.yml
ENV_FILE ?= .env
DOCKER_COMPOSE_MAIN_CMD=docker compose -f $(DOCKER_COMPOSE_MAIN) --env-file ${ENV_FILE}

run_service:
	 ${DOCKER_COMPOSE_MAIN_CMD} up app -d --build

%:
	@:
