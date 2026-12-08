FROM python:3.11-slim
ARG INSTALL_ML=0
ENV PYTHONUNBUFFERED=1 DATA_DIR=/tmp/fieldnote FASTEMBED_CACHE_PATH=/tmp/fastembed
RUN useradd -m -u 1000 app
WORKDIR /app
COPY requirements.txt requirements-ml.txt ./
RUN pip install --no-cache-dir -r requirements.txt && if [ "$INSTALL_ML" = "1" ]; then pip install --no-cache-dir -r requirements-ml.txt; fi
COPY . .
RUN mkdir -p /tmp/fieldnote /tmp/fastembed && chown -R app:app /app /tmp/fieldnote /tmp/fastembed
USER app
EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
