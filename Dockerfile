FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8080 \
    REQUIRE_DB_CHECKSUM=1 \
    ALLOW_LOCALHOST_ORIGIN=0 \
    FUSION_PUBLIC_DB=/app/data/fusion_public_v21.db

RUN groupadd --gid 10001 mcpuser \
    && useradd --uid 10001 --gid 10001 --shell /usr/sbin/nologin --create-home mcpuser \
    && mkdir -p /app/data /app/scripts \
    && chown -R mcpuser:mcpuser /app

WORKDIR /app

# Explicit allowlist COPY (never COPY . .)
COPY --chown=mcpuser:mcpuser fusion_public_mcp.py /app/fusion_public_mcp.py
COPY --chown=mcpuser:mcpuser http_server.py /app/http_server.py
COPY --chown=mcpuser:mcpuser data/rights_manifest.json /app/data/rights_manifest.json
COPY --chown=mcpuser:mcpuser data/fusion_public_v21.db /app/data/fusion_public_v21.db

# Enforce read-only permissions on code and public DB
RUN chmod 0444 /app/fusion_public_mcp.py /app/http_server.py /app/data/rights_manifest.json /app/data/fusion_public_v21.db

USER mcpuser

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8080\")}/health', timeout=3)" || exit 1

CMD ["python", "/app/http_server.py"]
