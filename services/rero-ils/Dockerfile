FROM python:3.9-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl gcc g++ libpq-dev libxml2-dev libxslt-dev \
    libjpeg-dev libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# Clone RERO-ILS dari GitHub RERO+
RUN git clone --depth=1 https://github.com/rero/rero-ils.git /app/rero-ils

WORKDIR /app/rero-ils

RUN pip install --no-cache-dir --upgrade pip setuptools wheel
RUN pip install --no-cache-dir -e ".[all]" || pip install --no-cache-dir -e .

COPY config/ /app/rero-ils/config/

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:5000/ping || exit 1

CMD ["gunicorn", "-b", "0.0.0.0:5000", "--workers", "4", \
     "--timeout", "120", "invenio_app.wsgi:application"]
