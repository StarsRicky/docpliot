FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 APP_PORT=8001
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 pilot && mkdir /app/data && chown pilot /app/data
COPY app ./app
USER pilot
CMD ["python", "-m", "app.server"]
