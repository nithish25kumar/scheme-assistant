FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
WORKDIR /app
ENV HF_HOME=/app/models HF_HUB_DISABLE_XET=1 UV_COMPILE_BYTECODE=1
COPY . .
RUN uv sync --frozen --no-dev
# Put the search model in the image, so that a cold start downloads nothing.
RUN .venv/bin/python -c "from scheme_assistant.embed import embed; embed(['ready'], 'query')"
ENV HF_HUB_OFFLINE=1
RUN useradd --no-create-home app && chown -R app /app/models
USER app
EXPOSE 8000
CMD [".venv/bin/scheme-assistant-web", "--host", "0.0.0.0"]
