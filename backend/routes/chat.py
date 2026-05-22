from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import Dict, Any, List

from backend.services.nlp_pipeline import NLPPipeline
from backend.services.response_generator import ResponseGenerator
from backend.services.kafka_logger import KafkaLogger
from backend.services.session_manager import SessionManager

router = APIRouter()

# Initialize Singletons
nlp_pipeline = NLPPipeline.get_instance()
response_gen = ResponseGenerator.get_instance()
kafka_logger = KafkaLogger.get_instance()
session_manager = SessionManager.get_instance()

class ChatRequest(BaseModel):
    user_id: str
    message: str

class ChatResponse(BaseModel):
    response: str
    intent: str
    confidence: float
    entities: List[Dict[str, Any]]
    sentiment: Dict[str, Any]
    session_id: str

@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
        
    # 1. Retrieve or create session
    session = session_manager.get_or_create_session(request.user_id)
    session_id = session.get("session_id")
    
    # 2. Add user message to session
    session_manager.add_message(request.user_id, session_id, "user", request.message)
    
    # 3. Process text through NLP pipeline
    nlp_result = nlp_pipeline.process(request.message)
    
    # 4. Generate bot response
    bot_response_text = response_gen.generate(nlp_result)
    
    # 5. Add bot response to session
    bot_metadata = {
        "intent": nlp_result["intent"],
        "intent_confidence": nlp_result["intent_confidence"],
        "sentiment": nlp_result["sentiment"]
    }
    session_manager.add_message(request.user_id, session_id, "bot", bot_response_text, bot_metadata)
    
    # 6. Log to Kafka for Spark Streaming analytics
    kafka_logger.log_chat_event(request.user_id, request.message, nlp_result)
    
    # 7. Return to user
    return ChatResponse(
        response=bot_response_text,
        intent=nlp_result["intent"],
        confidence=nlp_result["intent_confidence"],
        entities=nlp_result["entities"],
        sentiment=nlp_result["sentiment"],
        session_id=session_id
    )

@router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await websocket.accept()
    session = session_manager.get_or_create_session(user_id)
    session_id = session.get("session_id")
    
    try:
        while True:
            # Wait for any message from the client
            data = await websocket.receive_text()
            
            # Process via the same logic
            session_manager.add_message(user_id, session_id, "user", data)
            nlp_result = nlp_pipeline.process(data)
            bot_response_text = response_gen.generate(nlp_result)
            
            bot_metadata = {
                "intent": nlp_result["intent"],
                "intent_confidence": nlp_result["intent_confidence"],
                "sentiment": nlp_result["sentiment"]
            }
            session_manager.add_message(user_id, session_id, "bot", bot_response_text, bot_metadata)
            kafka_logger.log_chat_event(user_id, data, nlp_result)
            
            # Send back JSON response
            response_payload = {
                "response": bot_response_text,
                "intent": nlp_result["intent"],
                "confidence": nlp_result["intent_confidence"],
                "entities": nlp_result["entities"],
                "sentiment": nlp_result["sentiment"],
                "session_id": session_id
            }
            await websocket.send_json(response_payload)
            
    except WebSocketDisconnect:
        print(f"WebSocket disconnected for user {user_id}")
