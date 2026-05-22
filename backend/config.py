import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "NLP Chatbot API"
    MONGODB_URL: str = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    KAFKA_BOOTSTRAP_SERVERS: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    KAFKA_CHAT_TOPIC: str = "chat-events"
    DISTILBERT_MODEL_PATH: str = os.getenv("DISTILBERT_MODEL_PATH", "./saved_models/distilbert-intent")
    SPACY_MODEL: str = "en_core_web_sm"

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
