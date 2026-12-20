# Backend image (scheduler + one-off pipeline commands).
# Two stages: the builder has uv and installs the third-party dependencies into a venv;
# the runtime stage copies only that venv plus the source, so the final image has no uv
# and no build caches. The project is run as scripts (python -m ...), not installed as a package.

# ---------- builder ----------
FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app

# Dependencies only: this layer is cached until pyproject.toml or uv.lock change
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --frozen --no-dev --no-install-project

# ---------- runtime ----------
FROM python:3.12-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TZ=Asia/Kolkata

RUN useradd --system --create-home --uid 1000 app
COPY --from=builder /opt/venv /opt/venv
COPY src /app/src

# Fail the build (not the running container) if the code or its dependencies are not importable
RUN python -c "import technical_analysis.scheduler, technical_analysis.strategies.registry; print('import check ok')"

USER app
WORKDIR /home/app

CMD ["python", "-m", "technical_analysis.scheduler"]
