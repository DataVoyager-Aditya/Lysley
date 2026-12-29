FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LYSLEY_DATA_DIR=/data

WORKDIR /opt/lysley
COPY search/ search/
COPY app/ app/
COPY site-draft/ site-draft/

RUN mkdir /data
CMD ["python", "-X", "utf8", "search/serve.py"]
