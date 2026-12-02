FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
ARG INSTALL_LOCAL_AI=false
COPY requirements-local-ai.txt .
RUN if [ "$INSTALL_LOCAL_AI" = "true" ]; then pip install --no-cache-dir -r requirements-local-ai.txt; fi
COPY . .
RUN useradd -m canvas && mkdir -p /app/storage /app/models && chown -R canvas:canvas /app
USER canvas
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
