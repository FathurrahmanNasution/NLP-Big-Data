from fastapi import APIRouter
from backend.services.session_manager import SessionManager
from backend.config import settings

router = APIRouter()
session_manager = SessionManager.get_instance()

@router.get("/summary")
def get_summary():
    """
    Returns basic summary statistics from the MongoDB analytics or sessions.
    In a full production scenario, this would query the aggregations produced by Spark.
    """
    if not session_manager.client:
        return {"error": "MongoDB not connected"}
        
    db = session_manager.client.chatbot_db
    
    total_sessions = db.sessions.count_documents({})
    
    # Note: Spark Streaming writes into `analytics` collection, 
    # but we can fallback to querying sessions directly for simple stats if needed.
    
    return {
        "total_sessions": total_sessions,
        "status": "Healthy"
    }

@router.get("/intents")
def get_intent_distribution():
    """
    Returns the count of each intent for charting.
    Queries the aggregated stats from Spark Streaming in `analytics.intent_counts`.
    """
    if not session_manager.client:
        return []
        
    db = session_manager.client.chatbot_db
    # Simplified query directly from sessions if spark hasn't written anything yet
    
    pipeline = [
        {"$unwind": "$messages"},
        {"$match": {"messages.role": "bot", "messages.intent": {"$exists": True}}},
        {"$group": {"_id": "$messages.intent", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    
    results = list(db.sessions.aggregate(pipeline))
    return [{"name": r["_id"], "value": r["count"]} for r in results]

@router.get("/sentiment-trend")
def get_sentiment_trend():
    """
    Returns the sentiment trend over time.
    """
    # Placeholder for Spark Streaming aggregation endpoint
    return [
        {"time": "10:00", "score": 0.8},
        {"time": "10:05", "score": 0.85},
        {"time": "10:10", "score": 0.75},
        {"time": "10:15", "score": 0.9}
    ]

@router.get("/volume")
def get_message_volume():
    """
    Returns message volume per minute/hour.
    """
    # Placeholder for Spark Streaming aggregation endpoint
    return [
        {"time": "10:00", "messages": 120},
        {"time": "10:05", "messages": 150},
        {"time": "10:10", "messages": 130},
        {"time": "10:15", "messages": 180}
    ]
