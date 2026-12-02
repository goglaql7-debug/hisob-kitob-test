FROM python:3.12-slim
WORKDIR /app
COPY bot/requirements.txt bot/requirements.txt
RUN pip install --no-cache-dir -r bot/requirements.txt
COPY bot bot
COPY web web
CMD ["uvicorn","bot.server:app","--host","0.0.0.0","--port","8000"]
