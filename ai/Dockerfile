FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATHGRAPH_AI_HOST=0.0.0.0 \
    PATHGRAPH_AI_HOME=/app/ai \
    PATHGRAPH_AI_ENVIRONMENT=production

WORKDIR /app

# This image is built with the repository root as the Docker context. Only the AI
# service, its source taxonomy, and the reviewed prerequisite seed enter the image.
COPY ai/pyproject.toml ai/requirements.txt ai/README.md /app/ai/
COPY ai/src/ /app/ai/src/
COPY ai/scripts/build_dataset.py /app/ai/scripts/build_dataset.py
COPY ai/data/raw/ /app/ai/data/raw/
COPY ai/models/all-MiniLM-L6-v2/pathgraph-model.json /app/ai/models/all-MiniLM-L6-v2/pathgraph-model.json
COPY knowledge/seeds/prerequisites.csv /app/knowledge/seeds/prerequisites.csv
COPY knowledge/computing/ /app/knowledge/computing/
COPY knowledge/resources/catalog.csv /app/knowledge/resources/catalog.csv

WORKDIR /app/ai
RUN python -m pip install --no-cache-dir -c requirements.txt ".[serve]" \
    && python scripts/build_dataset.py

EXPOSE 10000
CMD ["python", "-m", "pathgraph_ai.api"]
