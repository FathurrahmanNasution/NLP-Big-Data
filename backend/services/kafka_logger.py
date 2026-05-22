import json
from datetime import datetime
from kafka import KafkaProducer
from backend.config import settings

class KafkaLogger:
    _instance = None
    
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        print(f"Initializing Kafka Producer at {settings.KAFKA_BOOTSTRAP_SERVERS}...")
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                api_version=(0,10,2) # Specify API version to avoid warnings
            )
            print("Kafka Producer connected successfully.")
        except Exception as e:
            print(f"Warning: Failed to connect to Kafka. Logging to console instead. Error: {e}")
            self.producer = None

    def log_chat_event(self, user_id: str, message: str, nlp_result: dict):
        event = {
            "user_id": user_id,
            "message": message,
            "intent": nlp_result.get("intent"),
            "intent_confidence": nlp_result.get("intent_confidence"),
            "sentiment": nlp_result.get("sentiment", {}).get("label"),
            "sentiment_score": nlp_result.get("sentiment", {}).get("score"),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
        
        if self.producer:
            try:
                self.producer.send(settings.KAFKA_CHAT_TOPIC, value=event)
                # We do not flush synchronously for every message to keep API latency low
            except Exception as e:
                print(f"Failed to send to Kafka: {e}")
        else:
            print(f"KAFKA MOCK LOG: {json.dumps(event)}")
