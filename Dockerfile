FROM python:3.12-slim

WORKDIR /app
COPY . .

# Data lives in /app/data so docker-compose can mount a volume there.
RUN mkdir -p /app/data
ENV SHIFTMATE_DB=/app/data/shiftmate.db

EXPOSE 8000
CMD ["python", "main.py", "--host", "0.0.0.0", "--port", "8000", "--db", "/app/data/shiftmate.db", "--seed"]
