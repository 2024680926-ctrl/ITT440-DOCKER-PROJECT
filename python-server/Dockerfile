FROM python:3.12-slim

WORKDIR /app

# Install the MySQL library for Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py .

# Print logs immediately (no buffering)
ENV PYTHONUNBUFFERED=1

EXPOSE 5001

CMD ["python", "server.py"]
