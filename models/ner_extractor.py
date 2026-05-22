import spacy

class NERExtractor:
    def __init__(self, model="en_core_web_sm"):
        """
        Initialize the NER extractor.
        Requires the spacy model to be downloaded:
        python -m spacy download en_core_web_sm
        """
        print(f"Loading spaCy model: {model}...")
        self.nlp = spacy.load(model)

    def extract_entities(self, text: str):
        """
        Extract named entities from the text.
        Returns a list of dicts with entity text, label, and character offsets.
        """
        doc = self.nlp(text)
        entities = []
        for ent in doc.ents:
            entities.append({
                "text": ent.text,
                "label": ent.label_,
                "start_char": ent.start_char,
                "end_char": ent.end_char
            })
        return entities

if __name__ == "__main__":
    extractor = NERExtractor()
    test_text = "Apple is looking at buying U.K. startup for $1 billion next Wednesday."
    print(f"Testing NER on: '{test_text}'")
    results = extractor.extract_entities(test_text)
    for res in results:
        print(f" - {res['text']} [{res['label']}] (chars {res['start_char']}-{res['end_char']})")
