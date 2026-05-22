from pymongo import MongoClient
from backend.config import settings
import uuid
from datetime import datetime

class SessionManager:
    _instance = None
    
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        try:
            self.client = MongoClient(settings.MONGODB_URL, serverSelectionTimeoutMS=5000)
            # Verify connection
            self.client.admin.command('ping')
            self.db = self.client.chatbot_db
            self.collection = self.db.sessions
            
            # Create TTL index on 'last_updated' to expire sessions after 24 hours
            self.collection.create_index("last_updated", expireAfterSeconds=86400)
            # Index for quick lookup by user_id
            self.collection.create_index("user_id")
            
            print("SessionManager connected to MongoDB.")
        except Exception as e:
            print(f"Warning: Failed to connect to MongoDB. Error: {e}")
            self.client = None

    def get_or_create_session(self, user_id: str):
        if not self.client:
            return {"user_id": user_id, "session_id": str(uuid.uuid4()), "messages": []}
            
        # Find active session for user
        # We sort by last_updated to get the most recent session
        session = self.collection.find_one(
            {"user_id": user_id},
            sort=[("last_updated", -1)]
        )
        
        if not session:
            # Create new session
            session = {
                "user_id": user_id,
                "session_id": str(uuid.uuid4()),
                "messages": [],
                "created_at": datetime.utcnow(),
                "last_updated": datetime.utcnow()
            }
            self.collection.insert_one(session)
            
        return session
        
    def add_message(self, user_id: str, session_id: str, role: str, content: str, metadata: dict = None):
        if not self.client:
            return
            
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow()
        }
        
        if metadata:
            message.update(metadata)
            
        self.collection.update_one(
            {"session_id": session_id},
            {
                "$push": {"messages": message},
                "$set": {"last_updated": datetime.utcnow()}
            }
        )
