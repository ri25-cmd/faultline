FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY faultline ./faultline
COPY web ./web
COPY tests ./tests
COPY scripts ./scripts
RUN useradd --create-home --uid 10001 lab && chown -R lab:lab /app
USER lab
EXPOSE 8000
CMD ["python", "-m", "faultline", "serve", "--host", "0.0.0.0"]
