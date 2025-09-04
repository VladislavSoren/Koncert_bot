FROM python:3.10.6-slim-bullseye

WORKDIR /app

RUN echo "nameserver 2001:67c:27e4::64" > /etc/resolv.conf && \
    echo "deb [arch=$(dpkg --print-architecture)] http://deb.debian.org/debian bullseye main" > /etc/apt/sources.list && \
    echo "deb [arch=$(dpkg --print-architecture)] http://security.debian.org/debian-security bullseye-security main" >> /etc/apt/sources.list && \
    echo "deb [arch=$(dpkg --print-architecture)] http://deb.debian.org/debian bullseye-updates main" >> /etc/apt/sources.list

RUN apt-get update && apt-get install -y netcat

RUN pip install --upgrade pip "poetry==1.5.1"
RUN poetry config virtualenvs.create false --local

COPY poetry.lock pyproject.toml ./

RUN poetry install --no-ansi --only main

COPY . .

RUN chmod +x ./prestart.sh
ENTRYPOINT ["./prestart.sh"]
CMD ["python", "music_events_bot.py"]
