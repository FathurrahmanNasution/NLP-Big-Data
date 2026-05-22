import argparse
from pyspark.sql import SparkSession
from pyspark.ml.feature import Tokenizer, StopWordsRemover, HashingTF, IDF
from pyspark.ml import Pipeline

def run_spark_tfidf(limit=None):
    """
    Demonstrates extracting TF-IDF features using Spark MLlib
    over the cleaned conversation data stored in MongoDB.
    """
    print("Initializing Spark Session for MLlib...")
    spark = SparkSession.builder \
        .appName("SparkTFIDFFeatureExtraction") \
        .master("local[*]") \
        .config("spark.mongodb.read.connection.uri", "mongodb://localhost:27017/chatbot_db.clean_conversations") \
        .config("spark.mongodb.write.connection.uri", "mongodb://localhost:27017/chatbot_db.tfidf_features") \
        .config("spark.jars.packages", "org.mongodb.spark:mongo-spark-connector_2.12:10.2.1") \
        .getOrCreate()
    
    print("Reading data from MongoDB (chatbot_db.clean_conversations)...")
    try:
        df = spark.read.format("mongodb").load()
    except Exception as e:
        print(f"Error reading from MongoDB: {e}")
        print("Please ensure you have run the Kafka producer and Spark consumer first.")
        spark.stop()
        return

    if limit:
        df = df.limit(limit)
        
    if df.count() == 0:
        print("No records found in MongoDB. Aborting.")
        spark.stop()
        return

    print(f"Loaded {df.count()} records.")

    # We use the 'cleaned_text' field produced by the Phase 1 pipeline
    # If it's missing, fallback to 'text'
    if "cleaned_text" in df.columns:
        input_col = "cleaned_text"
    else:
        input_col = "text"
        
    # Drop rows where the input_col is null
    df = df.dropna(subset=[input_col])

    # 1. Tokenize text
    tokenizer = Tokenizer(inputCol=input_col, outputCol="tokens")
    
    # 2. Remove stop words
    remover = StopWordsRemover(inputCol="tokens", outputCol="filtered_tokens")
    
    # 3. Apply HashingTF (Term Frequency)
    hashingTF = HashingTF(inputCol="filtered_tokens", outputCol="rawFeatures", numFeatures=10000)
    
    # 4. Apply IDF (Inverse Document Frequency)
    idf = IDF(inputCol="rawFeatures", outputCol="features")
    
    # Build the pipeline
    pipeline = Pipeline(stages=[tokenizer, remover, hashingTF, idf])
    
    print("Fitting TF-IDF Pipeline...")
    model = pipeline.fit(df)
    
    print("Transforming data...")
    tfidf_df = model.transform(df)
    
    print("Showing sample output features:")
    tfidf_df.select(input_col, "features").show(5, truncate=False)
    
    print("Saving TF-IDF features back to MongoDB (chatbot_db.tfidf_features)...")
    try:
        tfidf_df.select("id", "movie_id", "timestamp", "features") \
            .write \
            .format("mongodb") \
            .mode("append") \
            .save()
        print("Successfully saved to MongoDB.")
    except Exception as e:
        print(f"Error saving to MongoDB: {e}")
        
    spark.stop()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="Limit the number of records to process for quick testing")
    args = parser.parse_args()
    
    run_spark_tfidf(limit=args.limit)
