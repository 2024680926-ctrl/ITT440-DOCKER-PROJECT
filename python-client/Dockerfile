FROM python:3.12-slim

WORKDIR /app

# Client only uses the standard library (socket), no extra packages needed
COPY client.py .

ENV PYTHONUNBUFFERED=1

CMD ["python", "client.py"]
