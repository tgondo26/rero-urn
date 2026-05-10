FROM python:3.9-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl gcc g++ libpq-dev libxml2-dev libxslt-dev \
    && rm -rf /var/lib/apt/lists/*

RUN git clone --depth=1 https://github.com/rero/rero-mef.git /app/rero-mef

WORKDIR /app/rero-mef

RUN pip install --no-cache-dir --upgrade pip setuptools wheel
RUN pip install --no-cache-dir -e ".[all]" || pip install --no-cache-dir -e .

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:5000/ping || exit 1

CMD ["gunicorn", "-b", "0.0.0.0:5000", "--workers", "2", \
     "--timeout", "120", "invenio_app.wsgi:application"]
