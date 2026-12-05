FROM python:3.13-slim
WORKDIR /app
COPY app/ ./app/
COPY branding/ ./branding/
RUN useradd --system --uid 10001 openseo
USER 10001
EXPOSE 8042
CMD ["python","-m","app.server"]
