"""
pipeline/spark_consumer.py
─────────────────────────────────────────────────────────────────────────────
PySpark batch job that:
  1. Reads raw utterance messages from Kafka topic `raw-conversations`
  2. Applies text cleaning transformations (HTML, whitespace, length filter)
  3. Writes cleaned data to MongoDB collection `chatbot_db.clean_conversations`

This is a BATCH read (not streaming) — it processes everything currently in
the Kafka topic in one Spark job. Run this after the Kafka producer has
ingested the corpus.

Dependencies (auto-downloaded by spark-submit via --packages):
  org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0
  org.mongodb.spark:mongo-spark-connector_2.12:10.3.0

Usage:
  python pipeline/spark_consumer.py

  Or via spark-submit (recommended for production):
  spark-submit \\
    --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0,org.mongodb.spark:mongo-spark-connector_2.12:10.3.0 \\
    pipeline/spark_consumer.py

Environment variables (from .env):
  KAFKA_BOOTSTRAP_SERVERS   default: localhost:9092
  KAFKA_TOPIC_RAW           default: raw-conversations
  MONGO_URI                 default: mongodb://localhost:27017
  MONGO_DB                  default: chatbot_db
  MONGO_COLLECTION_CORPUS   default: clean_conversations
  SPARK_MASTER              default: local[*]
  SPARK_APP_NAME            default: NLP-BigData-Chatbot
"""

import logging
import os

from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPIC_RAW = os.getenv("KAFKA_TOPIC_RAW", "raw-conversations")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "chatbot_db")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION_CORPUS", "clean_conversations")
SPARK_MASTER = os.getenv("SPARK_MASTER", "local[*]")
SPARK_APP_NAME = os.getenv("SPARK_APP_NAME", "NLP-BigData-Chatbot")

# Spark + Kafka + MongoDB connector packages
SPARK_PACKAGES = ",".join([
    "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0",
    "org.mongodb.spark:mongo-spark-connector_2.12:10.3.0",
])


# ─────────────────────────────────────────────
# Spark session
# ─────────────────────────────────────────────

def create_spark_session():
    """Create and return a SparkSession configured for Kafka + MongoDB."""
    from pyspark.sql import SparkSession

    spark = (
        SparkSession.builder
        .appName(SPARK_APP_NAME)
        .master(SPARK_MASTER)
        .config("spark.jars.packages", SPARK_PACKAGES)
        .config("spark.mongodb.write.connection.uri", MONGO_URI)
        .config("spark.mongodb.write.database", MONGO_DB)
        .config("spark.mongodb.write.collection", MONGO_COLLECTION)
        # Reduce verbosity
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.driver.memory", "2g")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    logger.info(f"SparkSession started. Master: {SPARK_MASTER}")
    return spark


# ─────────────────────────────────────────────
# Transformation logic (pure Spark SQL / UDFs)
# ─────────────────────────────────────────────

def clean_and_transform(df, spark):
    """
    Apply cleaning transformations to the raw Kafka messages DataFrame.

    Input schema (after JSON parsing):
      message_id, conversation_id, utterance_id, speaker,
      text, movie_id, movie_name, source, ingested_at

    Output schema (after cleaning):
      + cleaned_text: str   — cleaned version of text
      + word_count: int     — number of words in cleaned_text
      (rows with cleaned_text length < 3 words are filtered out)
    """
    from pyspark.sql import functions as F
    from pyspark.sql.types import StringType

    # 1. Parse Kafka value (binary) → JSON string → struct
    from pyspark.sql.types import StructType, StructField, StringType, IntegerType

    schema = StructType([
        StructField("message_id",       StringType(), True),
        StructField("conversation_id",  StringType(), True),
        StructField("utterance_id",     StringType(), True),
        StructField("speaker",          StringType(), True),
        StructField("text",             StringType(), True),
        StructField("movie_id",         StringType(), True),
        StructField("movie_name",       StringType(), True),
        StructField("source",           StringType(), True),
        StructField("ingested_at",      StringType(), True),
    ])

    parsed = df.select(
        F.from_json(F.col("value").cast("string"), schema).alias("data")
    ).select("data.*")

    # 2. Cleaning transformations
    cleaned = (
        parsed
        # Remove HTML tags
        .withColumn("cleaned_text", F.regexp_replace(F.col("text"), r"<[^>]+>", " "))
        # Remove URLs
        .withColumn("cleaned_text", F.regexp_replace(F.col("cleaned_text"), r"https?://\S+", ""))
        # Collapse whitespace
        .withColumn("cleaned_text", F.regexp_replace(F.col("cleaned_text"), r"\s+", " "))
        # Trim
        .withColumn("cleaned_text", F.trim(F.col("cleaned_text")))
        # Word count
        .withColumn("word_count", F.size(F.split(F.col("cleaned_text"), r"\s+")))
        # Add a processed timestamp
        .withColumn("processed_at", F.current_timestamp().cast("string"))
    )

    # 3. Filter: remove empty / too-short utterances (< 3 words)
    filtered = cleaned.filter(
        (F.col("cleaned_text").isNotNull()) &
        (F.length(F.col("cleaned_text")) > 5) &
        (F.col("word_count") >= 3)
    )

    return filtered


# ─────────────────────────────────────────────
# Main pipeline
# ─────────────────────────────────────────────

def run_pipeline():
    spark = create_spark_session()

    logger.info(f"Reading from Kafka topic '{KAFKA_TOPIC_RAW}' ...")

    # Read ALL messages currently in the topic (batch mode)
    raw_df = (
        spark.read
        .format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP_SERVERS)
        .option("subscribe", KAFKA_TOPIC_RAW)
        .option("startingOffsets", "earliest")
        .option("endingOffsets", "latest")
        .load()
    )

    raw_count = raw_df.count()
    logger.info(f"Raw messages read from Kafka: {raw_count:,}")

    if raw_count == 0:
        logger.warning("No messages found in Kafka topic. Run kafka_producer.py first.")
        spark.stop()
        return

    # Apply cleaning
    clean_df = clean_and_transform(raw_df, spark)

    clean_count = clean_df.count()
    logger.info(f"Messages after cleaning: {clean_count:,} (removed {raw_count - clean_count:,})")

    # Write to MongoDB
    logger.info(f"Writing to MongoDB: {MONGO_DB}.{MONGO_COLLECTION} ...")
    (
        clean_df.write
        .format("mongodb")
        .mode("overwrite")
        .save()
    )

    logger.info("✅ Spark pipeline complete. Data stored in MongoDB.")

    # Show sample
    logger.info("Sample records:")
    clean_df.select(
        "conversation_id", "speaker", "text", "cleaned_text", "word_count"
    ).show(10, truncate=60)

    spark.stop()


# ─────────────────────────────────────────────
# Entrypoint
# ─────────────────────────────────────────────

if __name__ == "__main__":
    run_pipeline()
