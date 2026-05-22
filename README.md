# NLP + Big Data Chatbot

A full-stack chatbot system combining NLP (DistilBERT, spaCy, HuggingFace) with Big Data infrastructure (Kafka, Spark Streaming, MongoDB) — built across 4 phases.

---

## Architecture

```
User → React UI (WebSocket) → FastAPI
                                 ├─► NLP Pipeline (DistilBERT + spaCy + HuggingFace)
                                 ├─► Kafka (chat-events topic)
                                 └─► MongoDB (sessions)
                                       ↕
                               Spark Streaming
                                       ↓
                               MongoDB (analytics)
```

**Big Data Pipeline:**
```
Cornell Corpus → Kafka (raw-conversations) → Spark Batch → MongoDB (clean_conversations)
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| NLP | DistilBERT, spaCy, HuggingFace Transformers |
| Big Data | Apache Spark 3.5, Apache Kafka, Spark MLlib |
| Storage | MongoDB 7.0 |
| Backend | FastAPI, Python 3.14 |
| Frontend | React + Vite + Tailwind CSS |
| Training | PyTorch 2.12 + CUDA 12.6 (RTX 5060) |
| Tracking | MLflow |

---

## Prerequisites

- **Python 3.10+** (project uses Python 3.14)
- **Docker Desktop** with WSL2 enabled
- **Java 11+** (required by PySpark) — install from [Adoptium](https://adoptium.net/)
- NVIDIA GPU with CUDA 12.6+ drivers (RTX 5060)
- Git

---

## Phase 1 — Environment & Data Pipeline Setup

### Step 1: Create Virtual Environment

```powershell
# Create venv
python -m venv .venv

# Activate it (PowerShell)
.venv\Scripts\activate
```

> You'll see `(.venv)` in your prompt when activated.

### Step 2: Install PyTorch (CUDA 12.6 for RTX 5060)

```powershell
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu126
```

### Step 3: Install All Other Dependencies

```powershell
pip install -r requirements.txt
```

### Step 4: Download spaCy English Model

```powershell
python -m spacy download en_core_web_sm
```

### Downloads & Generated Data (Auto)

The project downloads and generates large files locally. These are auto-created and gitignored.

- **Cornell Movie Dialogs Corpus**: auto-downloaded on first run of `python pipeline/kafka_producer.py` and cached in `data/raw/movie-corpus/`.
- **Processed data**: Spark ETL writes to `data/processed/`.
- **Model artifacts**: training scripts write to `saved_models/` and MLflow creates `mlruns/` and `mlflow.db`.

### Step 5: Verify GPU

```powershell
python -c "import torch; print('CUDA:', torch.cuda.is_available()); print('GPU:', torch.cuda.get_device_name(0))"
```

Expected output:
```
CUDA: True
GPU: NVIDIA GeForce RTX 5060
```

### Step 6: Start Docker Services

```powershell
# Pull images and start all containers
docker compose up -d

# Verify all services are healthy
docker compose ps
```

Expected services running:

| Service | URL |
|---------|-----|
| Kafka UI | http://localhost:9090 |
| Spark Master UI | http://localhost:8080 |
| Spark Worker UI | http://localhost:8081 |
| MLflow UI | http://localhost:5000 |
| MongoDB | localhost:27017 |
| Kafka | localhost:9092 |

### Step 7: Ingest Cornell Corpus → Kafka

```powershell
# Test mode (100 messages) — run this first to verify the pipeline
python pipeline/kafka_producer.py --test --count 100

# Full corpus (~400k+ utterances)
python pipeline/kafka_producer.py
```

The first run will automatically download the Cornell Movie Dialogs Corpus via `convokit`.

### Step 8: Run Spark ETL (Kafka → MongoDB)

```powershell
# Process Kafka messages → clean → store to MongoDB
python pipeline/spark_consumer.py
```

### Step 9: Verify Data in MongoDB

```powershell
docker exec -it nlp_mongodb mongosh chatbot_db --eval "db.clean_conversations.countDocuments()"
```

---

## Project Structure

```
NLP-Big-Data/
├── docker-compose.yml       # All infrastructure services
├── requirements.txt         # Python dependencies (pip)
├── .env                     # Configuration variables
├── README.md
│
├── data/                    # Datasets (auto-downloaded)
│   ├── raw/                 # Cornell Movie Dialogs (convokit)
│   └── processed/           # Intermediate outputs
│
├── pipeline/                # Phase 1: Data Pipeline
│   ├── preprocessing.py     # spaCy tokenize, lemmatize, stopwords
│   ├── kafka_producer.py    # Cornell corpus → Kafka stream
│   └── spark_consumer.py    # Kafka → clean → MongoDB
│
├── models/                  # Phase 2: NLP Models (coming soon)
├── backend/                 # Phase 3: FastAPI (coming soon)
├── frontend/                # Phase 4: React + Vite (coming soon)
│
├── notebooks/               # Jupyter notebooks
└── tests/                   # Unit & integration tests
```

---

## Phase 1 Deliverable ✅

End-to-end data pipeline:
**Raw Cornell corpus → Kafka topic → Spark ETL → cleaned corpus in MongoDB**

All infrastructure running locally via Docker Compose.

---

## Useful Commands

```powershell
# Activate venv (run this every new terminal session)
.venv\Scripts\activate

# Stop all Docker services
docker compose down

# View service logs
docker compose logs kafka
docker compose logs spark-master

# Restart a single service
docker compose restart kafka

# Run unit tests
pytest tests/test_pipeline.py -v

# Test spaCy preprocessing
python pipeline/preprocessing.py
```

---

## Service URLs (when Docker is running)

| Service | URL | Purpose |
|---------|-----|---------|
| Kafka UI | http://localhost:9090 | Browse Kafka topics & messages |
| Spark Master | http://localhost:8080 | Spark cluster dashboard |
| Spark Worker | http://localhost:8081 | Worker stats |
| MLflow | http://localhost:5000 | Experiment tracking (Phase 2+) |
| FastAPI | http://localhost:8000/docs | API docs (Phase 3+) |
