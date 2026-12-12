FROM python:3.13-slim
WORKDIR /app
COPY app/ ./app/
COPY branding/ ./branding/
RUN useradd --system --uid 10001 openseo && mkdir -p /data && chown 10001:10001 /data
USER 10001
EXPOSE 8042
CMD ["python","-m","app.server"]
