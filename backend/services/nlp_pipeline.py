import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
import spacy
from backend.config import settings
from datasets import load_dataset
import warnings

# Suppress some transformers warnings
warnings.filterwarnings("ignore", category=UserWarning)

class NLPPipeline:
    _instance = None
    
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        print("Initializing NLP Pipeline models...")
        self.device = 0 if torch.cuda.is_available() else -1
        
        # 1. Load Intent Classification Model (Fine-tuned DistilBERT)
        try:
            self.intent_tokenizer = AutoTokenizer.from_pretrained(settings.DISTILBERT_MODEL_PATH)
            self.intent_model = AutoModelForSequenceClassification.from_pretrained(settings.DISTILBERT_MODEL_PATH)
            # Move to GPU if available
            if self.device == 0:
                self.intent_model.to("cuda")
            self.intent_model.eval()
            print("Loaded fine-tuned intent classifier.")
        except Exception as e:
            print(f"Warning: Could not load intent model from {settings.DISTILBERT_MODEL_PATH}. Error: {e}")
            print("Falling back to a pipeline... (this means you didn't train it!)")
            self.intent_model = None
            
        # 2. Load NER Model (spaCy)
        try:
            self.nlp = spacy.load(settings.SPACY_MODEL)
            print(f"Loaded spaCy NER model ({settings.SPACY_MODEL}).")
        except Exception as e:
            print(f"Warning: Could not load spaCy model. Error: {e}")
            self.nlp = None

        # 3. Load Sentiment Analyzer (HuggingFace Pipeline)
        try:
            self.sentiment_analyzer = pipeline(
                "sentiment-analysis", 
                model="distilbert-base-uncased-finetuned-sst-2-english",
                device=self.device
            )
            print("Loaded sentiment analyzer.")
        except Exception as e:
            print(f"Warning: Could not load sentiment analyzer. Error: {e}")
            self.sentiment_analyzer = None

    def process(self, text: str):
        """
        Runs the text through the NLP models and returns a structured dictionary.
        """
        result = {
            "text": text,
            "intent": "unknown",
            "intent_confidence": 0.0,
            "entities": [],
            "sentiment": {"label": "NEUTRAL", "score": 0.0}
        }
        
        # Intent Classification
        if self.intent_model is not None:
            inputs = self.intent_tokenizer(text, return_tensors="pt", truncation=True, max_length=128)
            if self.device == 0:
                inputs = {k: v.to("cuda") for k, v in inputs.items()}
            with torch.no_grad():
                outputs = self.intent_model(**inputs)
                probs = torch.nn.functional.softmax(outputs.logits, dim=-1)
                confidence, predicted_class = torch.max(probs, dim=-1)
                
                # Get the string label
                intent_label = self.intent_model.config.id2label[predicted_class.item()]
                result["intent"] = intent_label
                result["intent_confidence"] = confidence.item()

        # NER Extraction
        if self.nlp is not None:
            doc = self.nlp(text)
            result["entities"] = [
                {"text": ent.text, "label": ent.label_, "start": ent.start_char, "end": ent.end_char}
                for ent in doc.ents
            ]

        # Sentiment Analysis
        if self.sentiment_analyzer is not None:
            sentiment_out = self.sentiment_analyzer(text)[0]
            result["sentiment"] = {
                "label": sentiment_out["label"],
                "score": sentiment_out["score"]
            }

        return result
