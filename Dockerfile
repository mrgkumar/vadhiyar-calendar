FROM python:3.12-slim

WORKDIR /app

# The backend imports the canonical root contracts at runtime. Build from the
# repository root so the image cannot accidentally ship a second vocabulary.
COPY backend/pyproject.toml ./
COPY backend/app ./app
COPY contracts ./contracts

RUN pip install --no-cache-dir '.[google]'

RUN addgroup --system app && adduser --system --ingroup app app
USER app

ENV PORT=8080
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
