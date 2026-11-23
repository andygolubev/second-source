FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir uv==0.12.23
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY second_source ./second_source
COPY queries ./queries
COPY fixtures ./fixtures
ENV SECOND_SOURCE_HOST=0.0.0.0 SECOND_SOURCE_DATA=/data
EXPOSE 8765
CMD ["/app/.venv/bin/python","-m","second_source.app"]
