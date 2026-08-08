FROM python:3.12-slim

WORKDIR /app

# This Dockerfile is usable with `docker build -f backend/Dockerfile .`.
# The build context must be the repository root because contracts are shared.
COPY backend/pyproject.toml ./
COPY backend/app ./app
COPY contracts ./contracts

RUN pip install --no-cache-dir '.[google]'
RUN addgroup --system app && adduser --system --ingroup app app
USER app
ENV PORT=8080
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
