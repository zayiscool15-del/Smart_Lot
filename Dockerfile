FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 SMARTLOT_DB=/tmp/smartlot/parking.sqlite3
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 smartlot
COPY app.py data.json ./
COPY templates ./templates
COPY static ./static
USER smartlot
EXPOSE 8000
CMD ["sh", "-c", "exec gunicorn --preload --bind 0.0.0.0:${PORT:-8000} 'app:create_app()'"]
