"""
pipeline/kafka_producer.py
─────────────────────────────────────────────────────────────────────────────
Download the Cornell Movie Dialogs Corpus via ConvoKit and stream each
conversation as a JSON message to Kafka topic `raw-conversations`.

This simulates a real-time data stream for the Big Data pipeline demo.

Usage:
  # Stream full corpus (220k exchanges)
  python pipeline/kafka_producer.py

  # Test mode — send only 50 messages then exit
  python pipeline/kafka_producer.py --test --count 50

  # Custom rate limit
  python pipeline/kafka_producer.py --rate 200

Environment variables (from .env):
  KAFKA_BOOTSTRAP_SERVERS  default: localhost:9092
  KAFKA_TOPIC_RAW          default: raw-conversations
  DATA_DIR                 default: ./data
"""

import argparse
import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from kafka import KafkaProducer
from kafka.errors import NoBrokersAvailable

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# Configuration from environment
# ─────────────────────────────────────────────
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPIC_RAW = os.getenv("KAFKA_TOPIC_RAW", "raw-conversations")
DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))


# ─────────────────────────────────────────────
# Dataset loading
# ─────────────────────────────────────────────

def download_cornell_corpus(data_dir: Path) -> list[dict]:
    """
    Download Cornell Movie Dialogs Corpus via ConvoKit and return a list of
    conversation dicts.

    Each dict has:
      - conversation_id: str
      - utterances: List[{"utterance_id": str, "speaker": str, "text": str}]
      - meta: dict (movie title, genre, etc.)
    """
    try:
        from convokit import Corpus, download
    except ImportError:
        raise ImportError(
            "convokit is not installed. Run: pip install convokit"
        )

    corpus_path = data_dir / "raw" / "movie-corpus"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "raw").mkdir(parents=True, exist_ok=True)

    if corpus_path.exists():
        logger.info(f"Loading cached corpus from {corpus_path} ...")
        corpus = Corpus(filename=str(corpus_path))
    else:
        logger.info("Downloading Cornell Movie Dialogs Corpus via ConvoKit ...")
        corpus = Corpus(filename=download("movie-corpus", data_dir=str(data_dir / "raw")))
        logger.info(f"Corpus downloaded to {corpus_path}")

    conversations = []
    for conv in corpus.iter_conversations():
        utterances = []
        for utt in conv.iter_utterances():
            text = utt.text or ""
            text = text.strip()
            if len(text) < 2:
                continue
            utterances.append({
                "utterance_id": utt.id,
                "speaker": utt.speaker.id if utt.speaker else "unknown",
                "text": text,
            })
        if len(utterances) >= 2:  # Only keep real conversations
            conversations.append({
                "conversation_id": conv.id,
                "utterances": utterances,
                "meta": {
                    "movie_id": conv.meta.get("movie_id", ""),
                    "movie_name": conv.meta.get("movie_name", ""),
                },
            })

    logger.info(f"Loaded {len(conversations):,} conversations from corpus.")
    return conversations


# ─────────────────────────────────────────────
# Kafka producer
# ─────────────────────────────────────────────

def create_producer(retries: int = 5, retry_delay: int = 3) -> KafkaProducer:
    """
    Create a KafkaProducer with JSON serialization.
    Retries if broker is not yet available (e.g. Docker still starting).
    """
    for attempt in range(1, retries + 1):
        try:
            producer = KafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                key_serializer=lambda k: k.encode("utf-8") if k else None,
                acks="all",           # Wait for full acknowledgment
                retries=3,
                linger_ms=10,         # Small batching delay
                compression_type="gzip",
            )
            logger.info(f"Connected to Kafka at {KAFKA_BOOTSTRAP_SERVERS}")
            return producer
        except NoBrokersAvailable:
            if attempt < retries:
                logger.warning(
                    f"Kafka not available (attempt {attempt}/{retries}). "
                    f"Retrying in {retry_delay}s ..."
                )
                time.sleep(retry_delay)
            else:
                raise


def send_conversations(
    producer: KafkaProducer,
    conversations: list[dict],
    topic: str,
    rate_limit: float = 100.0,
    max_count: int | None = None,
) -> int:
    """
    Stream conversations to Kafka as JSON messages.

    Each Kafka message represents a single utterance (not a full conversation),
    enriched with conversation context. This simulates a real-time chat stream.

    Args:
        producer: KafkaProducer instance.
        conversations: List of conversation dicts from load_cornell_corpus().
        topic: Kafka topic name.
        rate_limit: Max messages per second.
        max_count: Stop after this many messages (for testing).

    Returns:
        Total messages sent.
    """
    delay = 1.0 / rate_limit if rate_limit > 0 else 0
    total_sent = 0

    logger.info(
        f"Streaming to Kafka topic '{topic}' at {rate_limit} msg/sec "
        f"{'(test mode: ' + str(max_count) + ' messages)' if max_count else '(full corpus)'}"
    )

    for conv in conversations:
        for utt in conv["utterances"]:
            message = {
                "message_id": str(uuid.uuid4()),
                "conversation_id": conv["conversation_id"],
                "utterance_id": utt["utterance_id"],
                "speaker": utt["speaker"],
                "text": utt["text"],
                "movie_id": conv["meta"].get("movie_id", ""),
                "movie_name": conv["meta"].get("movie_name", ""),
                "source": "cornell-movie-dialogs",
                "ingested_at": datetime.now(timezone.utc).isoformat(),
            }

            producer.send(
                topic,
                key=conv["conversation_id"],
                value=message,
            )

            total_sent += 1

            if total_sent % 1000 == 0:
                producer.flush()
                logger.info(f"  Sent {total_sent:,} messages ...")

            if max_count and total_sent >= max_count:
                logger.info(f"Test mode: stopping after {max_count} messages.")
                producer.flush()
                return total_sent

            if delay:
                time.sleep(delay)

    producer.flush()
    logger.info(f"Done. Total messages sent: {total_sent:,}")
    return total_sent


# ─────────────────────────────────────────────
# CLI entrypoint
# ─────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stream Cornell Movie Dialogs to Kafka"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run in test mode (send a limited number of messages)",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=100,
        help="Number of messages to send in test mode (default: 100)",
    )
    parser.add_argument(
        "--rate",
        type=float,
        default=200.0,
        help="Messages per second (default: 200)",
    )
    parser.add_argument(
        "--topic",
        type=str,
        default=KAFKA_TOPIC_RAW,
        help=f"Kafka topic (default: {KAFKA_TOPIC_RAW})",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # Download / load corpus
    conversations = download_cornell_corpus(DATA_DIR)

    # Create Kafka producer
    producer = create_producer()

    try:
        total = send_conversations(
            producer=producer,
            conversations=conversations,
            topic=args.topic,
            rate_limit=args.rate,
            max_count=args.count if args.test else None,
        )
        logger.info(f"Pipeline complete. {total:,} utterances streamed to '{args.topic}'.")
    finally:
        producer.close()


if __name__ == "__main__":
    main()
