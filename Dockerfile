FROM ubuntu:24.04 AS blink1-builder

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

ARG BLINK1_TOOL_REF=v2.1.0

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates \
      git \
      build-essential \
      pkg-config \
      libusb-1.0-0-dev \
      libhidapi-dev \
      libudev-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src
RUN git clone --depth 1 --branch "${BLINK1_TOOL_REF}" https://github.com/todbot/blink1-tool.git /src
RUN make && install -m 0755 ./blink1-tool /usr/local/bin/blink1-tool

FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates \
      curl \
      python3 \
      python3-venv \
      libusb-1.0-0 \
      libhidapi-hidraw0 \
      libudev1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=blink1-builder /usr/local/bin/blink1-tool /usr/local/bin/blink1-tool

RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:${PATH}"

COPY pyproject.toml uv.lock README.md /app/
COPY blink_api /app/blink_api
COPY main.py /app/main.py

RUN uv sync --frozen --no-dev

EXPOSE 8000

CMD ["uv", "run", "blink-api"]
