FROM debian:bookworm-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-venv make tesseract-ocr python3-pil fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*
RUN python3 -m venv --system-site-packages /opt/m3 \
 && /opt/m3/bin/pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple 'torch==2.9.1+cpu'
ENV PATH="/opt/m3/bin:$PATH"
WORKDIR /work
