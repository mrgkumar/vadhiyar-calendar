FROM python:3.12-slim

WORKDIR /app

# Cloud Run source deployment uses the repository root as its build context.
# Keep the canonical contracts beside the backend package in the image.
COPY backend/pyproject.toml ./
COPY backend/app ./app
COPY contracts ./contracts

RUN pip install --no-cache-dir '.[google]'
RUN addgroup --system app && adduser --system --ingroup app app
USER app

ENV PORT=8080
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
