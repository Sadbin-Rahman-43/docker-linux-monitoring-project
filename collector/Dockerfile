FROM python:3.12-alpine

WORKDIR /app

COPY application.py /app/application.py

RUN addgroup -S appgroup && adduser -S appuser -G appgroup \
    && mkdir -p /data \
    && chown -R appuser:appgroup /app /data

ENV DATA_DIR=/data
EXPOSE 6000
VOLUME ["/data"]

USER appuser

CMD ["python", "/app/application.py"]
