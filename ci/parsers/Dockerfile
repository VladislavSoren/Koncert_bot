FROM python:3.10.6-slim-bullseye

# Установка зависимостей
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    wget \
    gnupg \
    ca-certificates \
    unzip \
    curl \
    libglib2.0-0 \
    libnss3 \
    libatk-bridge2.0-0 \
    libdrm-dev \
    libx11-xcb1 \
    libxcb-dri3-0 \
    libgbm1 \
    fonts-liberation \
    libappindicator3-1 \
    libasound2 \
    libatspi2.0-0 \
    libxkbcommon0 \
    xdg-utils \
    && rm -rf /var/lib/apt/lists/*

# Установка poetry
RUN pip install --upgrade pip "poetry==2.2.1"

# Установка Google Chrome
RUN wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb && \
    apt-get update && \
    apt-get install -y ./google-chrome-stable_current_amd64.deb || \
    apt-get install -f -y && \
    rm google-chrome-stable_current_amd64.deb

# Проверка версии Chrome
RUN CHROME_VERSION=$(google-chrome --version | awk '{print $3}') && \
    echo "Installed Chrome version: $CHROME_VERSION" && \
    # Извлекаем основную версию (например, 139 из 139.0.7258.154)
    CHROME_MAJOR_VERSION=$(echo $CHROME_VERSION | cut -d. -f1) && \
    echo "Major Chrome version: $CHROME_MAJOR_VERSION"

# УСТАНОВКА СОВМЕСТИМОГО ChromeDriver ДЛЯ Chrome 139 (КРИТИЧЕСКИ ВАЖНО!)
RUN CHROME_VERSION=$(google-chrome --version | awk '{print $3}') && \
    CHROME_MAJOR_VERSION=$(echo $CHROME_VERSION | cut -d. -f1) && \
    \
    # Для Chrome >= 115 используем новый источник
    if [ "$CHROME_MAJOR_VERSION" -ge 115 ]; then \
        echo "Using Chrome for Testing API (version >= 115)"; \
        # Получаем точную версию ChromeDriver, совместимую с нашей версией Chrome
        CHROMEDRIVER_VERSION=$(curl -s "https://googlechromelabs.github.io/chrome-for-testing/LATEST_RELEASE_STABLE"); \
        echo "Target ChromeDriver version: $CHROMEDRIVER_VERSION"; \
        # Скачиваем и устанавливаем
        wget -O /tmp/chromedriver.zip "https://storage.googleapis.com/chrome-for-testing-public/$CHROMEDRIVER_VERSION/linux64/chromedriver-linux64.zip" && \
        unzip /tmp/chromedriver.zip -d /usr/local/bin/ && \
        chmod +x /usr/local/bin/chromedriver-linux64/chromedriver && \
        ln -sf /usr/local/bin/chromedriver-linux64/chromedriver /usr/local/bin/chromedriver; \
    else \
        # Для старых версий Chrome
        echo "Using legacy ChromeDriver API (version < 115)"; \
        CHROMEDRIVER_VERSION=$(curl -s "https://chromedriver.storage.googleapis.com/LATEST_RELEASE_$CHROME_MAJOR_VERSION"); \
        wget -O /tmp/chromedriver.zip "https://chromedriver.storage.googleapis.com/$CHROMEDRIVER_VERSION/chromedriver_linux64.zip" && \
        unzip /tmp/chromedriver.zip -d /usr/local/bin/ && \
        chmod +x /usr/local/bin/chromedriver; \
    fi && \
    \
    # Проверяем установку
    echo "ChromeDriver version:" && \
    /usr/local/bin/chromedriver --version

# Установка зависимостей проекта
WORKDIR /app

COPY ./parsers/poetry.lock ./parsers/pyproject.toml ./
COPY ./parsers ./parsers

RUN poetry config virtualenvs.create false --local

RUN poetry install --no-ansi --only main

# Устанавливаем адаптер для отладки
RUN pip install debugpy
