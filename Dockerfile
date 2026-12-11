FROM debian:bookworm-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 make tesseract-ocr python3-pil fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /work
