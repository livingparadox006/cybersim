FROM python:3.13-slim

WORKDIR /app

# App code, static UI, knowledge base and tests
COPY app ./app
COPY static ./static
COPY knowledge ./knowledge
COPY tests ./tests

# Session data (SQLite) lives here; mount a volume to persist it
RUN mkdir -p /app/data
VOLUME ["/app/data"]

ENV CYBERSIM_HOST=0.0.0.0 \
    CYBERSIM_PORT=8123 \
    PYTHONUNBUFFERED=1

EXPOSE 8123

CMD ["python3", "app/server.py"]
