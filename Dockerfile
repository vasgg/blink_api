FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
      blink1-tool \
      ca-certificates \
      curl \
      python3 \
      python3-venv \
    && rm -rf /var/lib/apt/lists/*

RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:${PATH}"

COPY pyproject.toml uv.lock README.md /app/
COPY blink_api /app/blink_api
COPY main.py /app/main.py

RUN uv sync --frozen --no-dev

EXPOSE 8000

CMD ["uv", "run", "blink-api"]
