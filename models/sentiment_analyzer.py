from transformers import pipeline

class SentimentAnalyzer:
    def __init__(self, model_name="distilbert-base-uncased-finetuned-sst-2-english"):
        """
        Initialize the HuggingFace sentiment analysis pipeline.
        This model classifies text as POSITIVE or NEGATIVE.
        """
        print(f"Loading sentiment model: {model_name}...")
        # device=0 maps to the RTX 5060, device=-1 uses CPU
        import torch
        device = 0 if torch.cuda.is_available() else -1
        self.analyzer = pipeline("sentiment-analysis", model=model_name, device=device)

    def analyze(self, text: str):
        """
        Analyze sentiment of the given text.
        Returns a dictionary with 'label' and 'score'.
        """
        # The pipeline returns a list of dicts: [{'label': 'POSITIVE', 'score': 0.99}]
        result = self.analyzer(text)[0]
        return {
            "label": result["label"],
            "score": result["score"]
        }

if __name__ == "__main__":
    analyzer = SentimentAnalyzer()
    
    test_texts = [
        "I absolutely love this new feature!",
        "This is the worst experience I've ever had.",
        "It's okay, nothing special."
    ]
    
    for text in test_texts:
        res = analyzer.analyze(text)
        print(f"Text: '{text}' -> Sentiment: {res['label']} (Confidence: {res['score']:.4f})")
