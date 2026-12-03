FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    HF_HOME=/opt/granite-models/hf XDG_CACHE_HOME=/opt/granite-models/xdg \
    HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 libgl1 libgomp1 fontconfig fonts-liberation fonts-dejavu-core && fc-cache -f && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/pdfmd
RUN python -m pip install --upgrade pip && \
    python -m pip install "docling[vlm]>=2.155.0,<3" "transformers>=5.23.0,<6" "reportlab>=4,<5"
COPY runtime.py warmup.py /opt/pdfmd/
RUN python warmup.py
RUN useradd -m -u 10001 pdfmd && chown -R pdfmd:pdfmd /opt/granite-models && chmod -R a+rX /opt/pdfmd
USER pdfmd
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 PDFMD_GRANITE_PORT=8765
EXPOSE 8765
CMD ["python", "/opt/pdfmd/runtime.py"]
