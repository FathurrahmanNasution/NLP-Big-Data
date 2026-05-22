import random
from models.intent_labels import get_broad_category

class ResponseGenerator:
    _instance = None
    
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        # We can map the 150 intents or broad categories to templates
        self.templates = {
            "greeting": [
                "Hello! How can I help you today?",
                "Hi there! What can I do for you?",
                "Greetings! How may I assist?"
            ],
            "farewell": [
                "Goodbye! Have a great day.",
                "See you later! Let me know if you need anything else.",
                "Bye for now!"
            ],
            "out_of_scope": [
                "I'm sorry, I'm just a demo chatbot and I can't help with that yet.",
                "That's beyond my current capabilities. Can I help you with something else?",
                "I don't have information on that topic."
            ]
        }
        
    def generate(self, nlp_result: dict) -> str:
        intent = nlp_result.get("intent", "unknown")
        entities = nlp_result.get("entities", [])
        
        # 1. Try to use entity-specific responses for personalization
        person_entities = [e["text"] for e in entities if e["label"] == "PERSON"]
        if person_entities and intent == "greeting":
            return f"Hello {person_entities[0]}! How can I assist you today?"
            
        # 2. Fall back to intent or category templates
        # Check if there are specific templates for this exact intent
        if intent in self.templates:
            return random.choice(self.templates[intent])
            
        # 3. Use broad category templates
        # Note: We need to import the mapping from models/intent_labels.py
        # For simplicity in Phase 3, we just provide generic responses for unsupported intents
        category = get_broad_category(intent)
        if category in self.templates:
             return random.choice(self.templates[category])
             
        # 4. Default fallback
        return f"I understand you're asking about '{intent}'. I'm currently a prototype and don't have a fully written response for this, but I've noted your intent!"
