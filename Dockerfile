# syntax=docker/dockerfile:1
#
# Build:   docker build -t health-assistant .
#          docker build --build-arg PRELOAD_MODELS=true -t health-assistant .   # bake in model weights (~1.5 GB larger)
# Run:     docker run -p 8000:8000 -v "$(pwd)/data:/data" health-assistant
#
# /data must contain processed/ (chunks, embeddings, reports) and index/ (medlineplus.faiss),
# created locally with `python -m scripts.build_index`. Data is not baked into the image.
# Without PRELOAD_MODELS, mount a volume at /opt/hf so weights download only once:
#          -v hf-cache:/opt/hf
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    NLTK_DATA=/usr/local/share/nltk_data \
    HF_HOME=/opt/hf \
    HEALTH_DATA_DIR=/data \
    GENERATION_DEVICE=cpu

WORKDIR /app

# The default PyPI torch wheel pulls several GB of CUDA libraries. Use the CPU-only index;
# to use plain PyPI instead: --build-arg TORCH_INDEX_URL=https://pypi.org/simple
ARG TORCH_INDEX_URL=https://download.pytorch.org/whl/cpu

# 1. Dependencies: read from pyproject.toml (base + retrieval extra) so the image and the
#    project cannot drift, and so this layer is rebuilt only when pyproject.toml changes.
#    The project itself is not pip-installed; it runs from /app, which keeps config.py's
#    BASE_DIR (prompts/, data/) pointing at /app.
COPY pyproject.toml ./
RUN python -c "import tomllib; p = tomllib.load(open('pyproject.toml', 'rb'))['project']; print('\n'.join(p['dependencies'] + p['optional-dependencies']['retrieval']))" > /tmp/requirements.txt \
 && pip install --extra-index-url "$TORCH_INDEX_URL" -r /tmp/requirements.txt

# 2. textstat downloads the NLTK CMU dictionary on first use. Fetch it now so scoring works
#    in an offline container, and fail the build if readability scoring doesn't run.
RUN python -m nltk.downloader -d "$NLTK_DATA" cmudict \
 && python -c "import textstat; print('readability smoke test:', textstat.smog_index('One short test sentence. Another sentence follows it. A third sentence ends.'))"

# 3. Optional: bake model weights into the image. Revisions must match
#    helper_lib/model.py, helper_lib/reranker.py and data/processed/embedding_report.json.
ARG PRELOAD_MODELS=false
RUN if [ "$PRELOAD_MODELS" = "true" ]; then \
      python -c "from huggingface_hub import snapshot_download as get; skip = ['*.bin', '*.h5', '*.msgpack', '*.onnx', '*.ot', 'onnx/*', 'openvino/*']; [get(repo, revision=rev, ignore_patterns=skip) for repo, rev in (('Qwen/Qwen2.5-0.5B-Instruct', '7ae557604adf67be50417f59c2c2f167def9a775'), ('cross-encoder/ms-marco-MiniLM-L6-v2', '233902d25c440f23af6f7d6e94d2946bac0bee0a'), ('BAAI/bge-small-en-v1.5', '5c38ec7c405ec4b44b94cc5a9bb96e735b38267a'))]"; \
    fi

# 4. Non-root user, then application code (changes most often, so it comes last).
RUN useradd --create-home --uid 1000 app \
 && mkdir -p /data "$HF_HOME" \
 && chown -R app:app /data "$HF_HOME"
COPY main.py config.py ./
COPY app ./app
COPY helper_lib ./helper_lib
COPY scripts ./scripts
COPY prompts ./prompts
USER app

EXPOSE 8000
# /health currently reports "ok" even when data or models are missing; it only proves the
# server is up until a real pipeline_ready check is implemented.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

# One worker on purpose: each worker would load its own copy of the generation model.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
