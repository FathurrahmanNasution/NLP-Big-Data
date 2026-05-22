# Data Flow & Architecture

This document describes the end-to-end data flow for the NLP Big Data Chatbot system.

## 1. High-Level Architecture

The system is built on a scalable microservices architecture incorporating Big Data tools (Spark, Kafka) and modern ML frameworks (PyTorch, HuggingFace).

```mermaid
graph TD
    A[React/Vite Frontend] <-->|WebSocket & REST API| B[FastAPI Backend]
    
    subgraph "Big Data Processing"
        B -->|Chat Events| C[Kafka Topic: chat-events]
        C -->|Consumes| D[Spark Structured Streaming]
        D -->|Aggregated Analytics| E[(MongoDB: analytics)]
    end
    
    subgraph "NLP Pipeline (PyTorch)"
        B -->|Raw Text| F[DistilBERT Intent Classifier]
        B -->|Raw Text| G[spaCy NER]
        B -->|Raw Text| H[HF Sentiment Analyzer]
    end
    
    subgraph "Storage"
        B -->|Session History| I[(MongoDB: sessions)]
        E -.->|Reads| B
    end
```

## 2. Component Details

### Frontend (React + Vite)
- **Chat UI**: Establishes a WebSocket connection for low-latency bidirectional communication. Render NER tags inline based on the backend response.
- **Analytics Dashboard**: Polls the `/api/analytics` REST endpoints every 5 seconds to visualize Spark Streaming aggregations using Recharts.

### Backend (FastAPI)
- **`/api/chat`**: 
  - Manages session state via MongoDB.
  - Orchestrates the `NLPPipeline`.
  - Publishes incoming messages and ML outputs to the Kafka `chat-events` topic asynchronously.
  - Uses `ResponseGenerator` to produce a bot reply based on intent rules and NER entities.
- **`/api/analytics`**: 
  - Retrieves real-time aggregations from MongoDB to serve to the dashboard.

### NLP Pipeline (PyTorch/spaCy)
Loaded as a singleton into the FastAPI memory space:
1. **Intent Classification**: Custom fine-tuned DistilBERT model. Classifies into 150 intents.
2. **NER**: `en_core_web_sm` model via spaCy extracts PERSON, ORG, LOC, GPE.
3. **Sentiment Analysis**: Off-the-shelf DistilBERT SST-2 pipeline.

### Big Data Analytics (Kafka & Spark)
- **Kafka Logger**: Fire-and-forget publishing ensures the API remains highly responsive.
- **Spark Streaming (`analytics_stream.py`)**: Subscribes to `chat-events`. Computes 1-minute tumbling windows to calculate throughput and average sentiment polarity. Saves results via `foreachBatch` to `chatbot_db.analytics`.

## 3. Deployment Flow

For a local deployment:
1. Start the data infrastructure: `docker-compose up -d`
2. Run the Spark analytics stream: `python backend/spark_streaming/analytics_stream.py`
3. Run the FastAPI backend: `uvicorn backend.main:app --reload`
4. Run the React frontend: `npm run dev` inside `/frontend`

## 4. Hardware Acceleration
The intent classification model utilizes CUDA (`fp16`) optimizations. Ensure the `DISTILBERT_MODEL_PATH` environment variable points to the trained output directory (e.g., `./saved_models/distilbert-intent`).
