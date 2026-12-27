FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/home/quizzy \
    XDG_CACHE_HOME=/home/quizzy/.cache

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg ca-certificates curl tini unzip \
    && rm -rf /var/lib/apt/lists/*

# Deno is required by the project's pinned yt-dlp setup.
ARG DENO_VERSION=2.6.1
RUN curl -fsSL https://deno.land/install.sh -o /tmp/install-deno.sh \
    && DENO_INSTALL=/usr/local sh /tmp/install-deno.sh "v${DENO_VERSION}" \
    && rm /tmp/install-deno.sh

WORKDIR /app
COPY BACKEND/requirements.txt /app/requirements.txt
RUN python -m pip install --upgrade pip \
    && python -m pip install -r /app/requirements.txt

RUN groupadd --system --gid 10001 quizzy \
    && useradd --system --uid 10001 --gid quizzy --home-dir /home/quizzy \
       --create-home --shell /usr/sbin/nologin quizzy \
    && mkdir -p /app /data /home/quizzy/.cache/whisper \
    && chown -R quizzy:quizzy /app /data /home/quizzy

COPY --chown=quizzy:quizzy BACKEND/ /app/

USER 10001:10001
EXPOSE 8000
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py check --deploy && gunicorn core.wsgi:application --bind 0.0.0.0:8000 --workers 1 --threads 2 --timeout 900"]
