FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements-server.txt ./
RUN python -m pip install --no-cache-dir -r requirements-server.txt \
    && groupadd --gid 10001 raziel \
    && useradd --uid 10001 --gid 10001 --create-home --shell /usr/sbin/nologin raziel \
    && install -d -m 0700 -o raziel -g raziel /app/keys

COPY core/ ./core/
COPY adapters/ ./adapters/
COPY static/ ./static/

USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=5 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).close()"]
CMD ["sh", "-c", "umask 077; exec python -m uvicorn core.server:app --host 0.0.0.0 --port 8000"]
