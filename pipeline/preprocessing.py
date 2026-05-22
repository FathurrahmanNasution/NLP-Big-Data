"""
pipeline/preprocessing.py
─────────────────────────────────────────────────────────────────────────────
spaCy-based NLP preprocessing pipeline.

Steps:
  1. Tokenize
  2. Remove stopwords + punctuation + whitespace tokens
  3. Lemmatize
  4. Extract POS tags

Output schema:
  {
    "original_text": str,
    "tokens": List[str],
    "lemmas": List[str],
    "pos_tags": List[str],
    "token_count": int,
    "lemma_count": int,
  }

Usage:
  from pipeline.preprocessing import NLPPreprocessor
  preprocessor = NLPPreprocessor()
  result = preprocessor.process("Hello, how are you doing?")
"""

import re
import logging
from typing import Optional

import spacy
from spacy.language import Language

logger = logging.getLogger(__name__)


class NLPPreprocessor:
    """spaCy NLP preprocessing pipeline."""

    def __init__(self, model: str = "en_core_web_sm", disable: Optional[list] = None):
        """
        Args:
            model: spaCy model name. Defaults to 'en_core_web_sm'.
            disable: List of pipeline components to disable for speed.
                     E.g. ['ner', 'parser'] when only tokenization is needed.
        """
        disable = disable or ["ner", "parser"]
        logger.info(f"Loading spaCy model: {model} ...")
        self.nlp: Language = spacy.load(model, disable=disable)
        logger.info("spaCy model loaded.")

    # ─────────────────────────────────────────
    # Public API
    # ─────────────────────────────────────────

    def process(self, text: str) -> dict:
        """
        Full preprocessing pipeline for a single text string.

        Returns:
            dict with keys: original_text, tokens, lemmas, pos_tags,
                            token_count, lemma_count
        """
        cleaned = self._clean_raw_text(text)
        doc = self.nlp(cleaned)

        tokens = []
        lemmas = []
        pos_tags = []

        for token in doc:
            if self._is_valid_token(token):
                tokens.append(token.text.lower())
                lemmas.append(token.lemma_.lower())
                pos_tags.append(token.pos_)

        return {
            "original_text": text,
            "cleaned_text": cleaned,
            "tokens": tokens,
            "lemmas": lemmas,
            "pos_tags": pos_tags,
            "token_count": len(tokens),
            "lemma_count": len(lemmas),
        }

    def process_batch(self, texts: list[str], batch_size: int = 256) -> list[dict]:
        """
        Process a batch of texts efficiently using spaCy's pipe.

        Args:
            texts: List of raw text strings.
            batch_size: spaCy nlp.pipe batch size.

        Returns:
            List of processed dicts.
        """
        cleaned_texts = [self._clean_raw_text(t) for t in texts]
        results = []

        for i, doc in enumerate(self.nlp.pipe(cleaned_texts, batch_size=batch_size)):
            tokens, lemmas, pos_tags = [], [], []
            for token in doc:
                if self._is_valid_token(token):
                    tokens.append(token.text.lower())
                    lemmas.append(token.lemma_.lower())
                    pos_tags.append(token.pos_)

            results.append({
                "original_text": texts[i],
                "cleaned_text": cleaned_texts[i],
                "tokens": tokens,
                "lemmas": lemmas,
                "pos_tags": pos_tags,
                "token_count": len(tokens),
                "lemma_count": len(lemmas),
            })

        return results

    # ─────────────────────────────────────────
    # Private helpers
    # ─────────────────────────────────────────

    @staticmethod
    def _clean_raw_text(text: str) -> str:
        """
        Light cleaning before spaCy tokenization.
        - Strip HTML tags
        - Collapse whitespace
        - Strip leading/trailing whitespace
        """
        # Remove HTML/XML tags
        text = re.sub(r"<[^>]+>", " ", text)
        # Remove URLs
        text = re.sub(r"http\S+|www\.\S+", "", text)
        # Collapse multiple spaces/newlines
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    @staticmethod
    def _is_valid_token(token) -> bool:
        """
        Filter out stopwords, punctuation, whitespace, and very short tokens.
        """
        return (
            not token.is_stop
            and not token.is_punct
            and not token.is_space
            and len(token.text) > 1
        )


# ─────────────────────────────────────────────────────────────────────────────
# CLI smoke test
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    sample_texts = [
        "Hello! How are you doing today?",
        "I really love watching science fiction movies, especially ones with aliens.",
        "Could you please tell me where the nearest hospital is located?",
    ]

    preprocessor = NLPPreprocessor()

    for text in sample_texts:
        result = preprocessor.process(text)
        print(f"\nOriginal : {result['original_text']}")
        print(f"Tokens   : {result['tokens']}")
        print(f"Lemmas   : {result['lemmas']}")
        print(f"POS Tags : {result['pos_tags']}")
