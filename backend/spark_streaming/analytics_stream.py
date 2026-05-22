import os
from pyspark.sql import SparkSession
from pyspark.sql.functions import from_json, col, window, avg, count, when
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, TimestampType

# Define the schema of the Kafka events sent from backend/services/kafka_logger.py
chat_event_schema = StructType([
    StructField("user_id", StringType(), True),
    StructField("message", StringType(), True),
    StructField("intent", StringType(), True),
    StructField("intent_confidence", DoubleType(), True),
    StructField("sentiment", StringType(), True),
    StructField("sentiment_score", DoubleType(), True),
    StructField("timestamp", TimestampType(), True)
])

def run_streaming_analytics():
    print("Initializing Spark Structured Streaming for Chat Analytics...")
    
    # Fix for Windows: java.lang.UnsatisfiedLinkError: NativeIO$Windows.access0
    hadoop_home = os.path.abspath("hadoop")
    os.environ["HADOOP_HOME"] = hadoop_home
    os.environ["PATH"] += os.pathsep + os.path.join(hadoop_home, "bin")

    spark = SparkSession.builder \
        .appName("ChatbotAnalyticsStreaming") \
        .master("local[*]") \
        .config("spark.mongodb.write.connection.uri", "mongodb://localhost:27017/chatbot_db.analytics") \
        .config("spark.jars.packages", "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0,org.mongodb.spark:mongo-spark-connector_2.12:10.4.0") \
        .getOrCreate()
        
    spark.sparkContext.setLogLevel("WARN")

    # 1. Read from Kafka topic 'chat-events'
    kafka_df = spark.readStream \
        .format("kafka") \
        .option("kafka.bootstrap.servers", "localhost:9092") \
        .option("subscribe", "chat-events") \
        .option("startingOffsets", "latest") \
        .load()

    # 2. Parse JSON
    parsed_df = kafka_df.select(
        from_json(col("value").cast("string"), chat_event_schema).alias("data")
    ).select("data.*")

    # 3. Calculate sentiment polarity
    # Convert POSITIVE/NEGATIVE to 1.0/-1.0
    sentiment_df = parsed_df.withColumn(
        "sentiment_polarity",
        when(col("sentiment") == "POSITIVE", col("sentiment_score"))
        .when(col("sentiment") == "NEGATIVE", col("sentiment_score") * -1)
        .otherwise(0.0)
    )

    # 4. Aggregations (1-minute tumbling windows)
    windowed_aggregations = sentiment_df \
        .withWatermark("timestamp", "5 minutes") \
        .groupBy(
            window(col("timestamp"), "1 minute")
        ) \
        .agg(
            count("*").alias("total_messages"),
            avg("sentiment_polarity").alias("avg_sentiment")
        )

    # Note: We'd ideally also do intent distribution, but windowed aggregations with multiple complex metrics 
    # might require multiple streaming queries. We'll stick to a unified metric stream for this demo.

    # 5. Write to MongoDB
    # In Structured Streaming, we use foreachBatch to write to MongoDB
    def write_to_mongo(df, epoch_id):
        # We unnest the window struct for easier querying in MongoDB
        clean_df = df.select(
            col("window.start").alias("window_start"),
            col("window.end").alias("window_end"),
            col("total_messages"),
            col("avg_sentiment")
        )
        
        clean_df.write \
            .format("mongodb") \
            .mode("append") \
            .save()

    print("Starting stream... writing aggregated metrics to MongoDB (chatbot_db.analytics).")
    
    query = windowed_aggregations.writeStream \
        .outputMode("append") \
        .foreachBatch(write_to_mongo) \
        .start()
        
    query.awaitTermination()

if __name__ == "__main__":
    run_streaming_analytics()
