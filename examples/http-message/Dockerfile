FROM python:3.14-slim
WORKDIR /srv
COPY message.txt .
EXPOSE 8080
CMD ["python", "-m", "http.server", "8080", "--bind", "0.0.0.0"]
