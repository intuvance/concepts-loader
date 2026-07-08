FROM python:3.11-slim

WORKDIR /app

COPY fetch_concepts.py /app/fetch_concepts.py

RUN pip install --no-cache-dir requests

ENTRYPOINT ["python3", "/app/fetch_concepts.py"]
