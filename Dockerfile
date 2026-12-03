FROM python:3.12-slim
# Swiss Ephemeris (pyswisseph) va compilata: servono i compilatori C e C++
RUN apt-get update && apt-get install -y --no-install-recommends gcc g++ libc6-dev \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
ENV PORT=8000
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
