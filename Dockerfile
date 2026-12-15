FROM python:3.11-slim

# FFmpeg, Node.js और जरूरी टूल्स इंस्टॉल करें
RUN apt-get update && apt-get install -y \
    ffmpeg \
    nodejs \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["sh", "-c", "gunicorn app:app --bind 0.0.0.0:${PORT:-5000}"]
