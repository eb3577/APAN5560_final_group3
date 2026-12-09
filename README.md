# Personalized Health Education Assistant

## Run with Docker

Start Docker Desktop and wait for the engine to be running. Run the commands
below from the repository root. An internet connection is needed to build the
image and download model weights on first use.

### Prepare the data

Download the prepared files from the team's shared Google Drive:

- [medlineplus_chunks_en.json](https://drive.google.com/open?id=1WE6pL6LT058WrMAfXMJpq92w6E7-hRxk)
- [medlineplus_embeddings.npy](https://drive.google.com/open?id=1hk95V3AFtmaf15ApYUF2W8_FDT820icI)
- [embedding_manifest.json](https://drive.google.com/open?id=1yTnybj0OrwhRR2FXsZ8WQKwg-FvV5dGS)

Place these files in `data/processed/`, keeping their filenames unchanged.
The matching embedding report is included in the repository:

```bash
mkdir -p data/processed data/index
cp step-2/embedding/embedding_report.json data/processed/embedding_report.json
```

The download links require access to the shared files. Data is not included in
the Docker image. To regenerate the artifacts instead, follow
[Step 1](step-1/README.md) and [Step 2](step-2/README.md).

### Build the image and search index

```bash
docker build -t health-assistant .
```

Build the index from the prepared data. This command also validates the artifacts:

```bash
docker run --rm \
  -v "$(pwd)/data:/data" \
  health-assistant python -m scripts.build_index
```

### Start the API

```bash
docker run --rm -p 8001:8000 \
  -v "$(pwd)/data:/data:ro" \
  -v health-model-cache:/opt/hf \
  health-assistant
```

Open **http://localhost:8001/docs**, select **POST /explain**, and click
**Try it out**. For example:

```json
{
  "question": "What are common symptoms of asthma?",
  "level": "simple",
  "mode": "baseline",
  "rerank": false
}
```

Levels are `simple`, `standard`, and `advanced`. Use `improved` mode to include
readability assessment and revision. Set `rerank` to `true` to enable reranking.

The first request downloads and loads the required models, so allow extra time.
The `health-model-cache` volume retains downloaded weights for later runs.
Improved mode may take longer because it can make additional generation calls.

Keep the terminal open while using the API. Press **Ctrl+C** to stop it.
The container is removed on exit; the mounted data and model-cache volume remain.
