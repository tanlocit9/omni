FROM ghcr.io/astral-sh/uv:0.10.3@sha256:7a88d4c4e6f44200575000638453a5a381db0ae31ad5c3a51b14f8687c9d93a3 AS uv
FROM python:3.14.5-slim@sha256:c845af9399020c7e562969a13689e929074a10fd057acd1b1fad06a2fb068e97 AS build
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /workspace
COPY pyproject.toml uv.lock ./
COPY apps/analyzer/pyproject.toml apps/analyzer/pyproject.toml
COPY apps/ingestor/pyproject.toml apps/ingestor/pyproject.toml
COPY apps/query-service/pyproject.toml apps/query-service/pyproject.toml
COPY libs/py-common libs/py-common
ARG SERVICE
ARG PROJECT
RUN uv sync --locked --no-dev --no-editable --package "${PROJECT}" --no-install-package "${PROJECT}"

FROM python:3.14.5-slim@sha256:c845af9399020c7e562969a13689e929074a10fd057acd1b1fad06a2fb068e97
ARG SERVICE
ENV PATH="/workspace/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
RUN groupadd --gid 10001 omni && useradd --uid 10001 --gid 10001 --no-create-home omni \
    && install -d -o omni -g omni /var/lib/omni-query
COPY --from=build /workspace/.venv /workspace/.venv
COPY configs/shared /workspace/configs/shared
WORKDIR /workspace/apps/${SERVICE}
COPY apps/${SERVICE}/main.py ./main.py
COPY apps/${SERVICE}/app ./app
RUN install -d -o omni -g omni /home/omni
USER omni
# Bind the extension to the locked DuckDB version and target architecture at build time.
# The runtime network needs access only to the configured object store.
RUN --mount=type=bind,source=configs/docker/install_query_httpfs.py,target=/tmp/install_query_httpfs.py if [ "${SERVICE}" = "query-service" ]; then python /tmp/install_query_httpfs.py; fi
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
