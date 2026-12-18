FROM python:3.12-slim
ENV DESK_HOME=/data PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml server.py storage.py review.tpl dashboard.tpl ./
COPY skills ./skills
RUN pip install --no-cache-dir . && useradd --create-home desk && mkdir -p /data && chown desk /data
USER desk
ENTRYPOINT ["linkedin-desk-mcp"]
