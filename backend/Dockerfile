FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir pdm

COPY pyproject.toml pdm.lock ./
COPY src ./src
RUN printf '' > README.md

RUN pdm install --prod
RUN pip install --no-cache-dir --target /app/.venv/lib/python3.12/site-packages "psycopg[binary]"

ENTRYPOINT ["pdm", "run", "python", "-m", "user_backend"]
