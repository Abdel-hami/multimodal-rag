FROM ghcr.io/astral-sh/uv:0.12.10-python3.12-trixie@sha256:d73126f2d0c4610199b1318acb5d655077820ae91b583da6fa6dbe97346d5676 AS systemdeps
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PYTHONPATH=/app
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-eng tesseract-ocr-ara libgomp1 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
FROM systemdeps AS runtime
ARG INSTALL_EVAL=false
COPY requirements.lock requirements-eval.lock /tmp/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system --require-hashes -r /tmp/requirements.lock \
    && if [ "$INSTALL_EVAL" = "true" ]; then uv pip install --system --require-hashes -r /tmp/requirements-eval.lock; fi
COPY src/ /app/
COPY alembic.ini /app/alembic.ini
# The application source is /app in the image; preserve the existing package layout.
RUN sed -i 's|%(here)s/src/models|%(here)s/models|; s|%(here)s/src$|%(here)s|' /app/alembic.ini
COPY docker/rag/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
EXPOSE 8000
ENTRYPOINT ["/entrypoint.sh"]
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM runtime AS test
COPY requirements-dev.lock /tmp/requirements-dev.lock
RUN --mount=type=cache,target=/root/.cache/uv uv pip install --system --require-hashes -r /tmp/requirements-dev.lock
COPY pytest.ini /app/pytest.ini
COPY tests/ /app/tests/
