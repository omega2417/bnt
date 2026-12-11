FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml .
RUN pip install --no-cache-dir .

COPY . .
ENV PYTHONPATH=/app/src

CMD ["python", "-m", "puvot.cli", "--help"]
