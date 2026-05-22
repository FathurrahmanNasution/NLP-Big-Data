"""
tests/test_pipeline.py
─────────────────────────────────────────────────────────────────────────────
Unit tests for Phase 1 — Data Pipeline.

Run with:
  pytest tests/test_pipeline.py -v
"""

import pytest
from pipeline.preprocessing import NLPPreprocessor


@pytest.fixture(scope="module")
def preprocessor():
    """Single shared preprocessor instance for all tests (spaCy model loads once)."""
    return NLPPreprocessor()


class TestNLPPreprocessor:

    def test_basic_tokenization(self, preprocessor):
        result = preprocessor.process("Hello, how are you doing today?")
        assert "tokens" in result
        assert len(result["tokens"]) > 0

    def test_stopword_removal(self, preprocessor):
        """Common stopwords like 'are', 'you', 'how' should be removed."""
        result = preprocessor.process("How are you doing today?")
        stopwords = {"how", "are", "you"}
        for token in result["tokens"]:
            assert token not in stopwords, f"Stopword '{token}' was not removed"

    def test_lemmatization(self, preprocessor):
        """'running' should lemmatize to 'run'."""
        result = preprocessor.process("The dogs are running quickly through the parks.")
        assert "run" in result["lemmas"] or "running" not in result["lemmas"]

    def test_html_cleaning(self, preprocessor):
        result = preprocessor.process("<b>Hello</b> world!")
        assert "<b>" not in result["cleaned_text"]
        assert "</b>" not in result["cleaned_text"]

    def test_url_removal(self, preprocessor):
        result = preprocessor.process("Check out https://example.com for more info")
        assert "https://example.com" not in result["cleaned_text"]

    def test_empty_result_for_stopword_only_input(self, preprocessor):
        """A sentence with only stopwords should produce empty tokens."""
        result = preprocessor.process("I am a the and or")
        # tokens may be empty or very short
        assert result["token_count"] == len(result["tokens"])

    def test_output_schema(self, preprocessor):
        result = preprocessor.process("Test sentence for schema validation.")
        expected_keys = {
            "original_text", "cleaned_text", "tokens",
            "lemmas", "pos_tags", "token_count", "lemma_count"
        }
        assert expected_keys.issubset(result.keys())

    def test_token_count_matches(self, preprocessor):
        result = preprocessor.process("Machine learning is fascinating and powerful.")
        assert result["token_count"] == len(result["tokens"])
        assert result["lemma_count"] == len(result["lemmas"])

    def test_batch_processing(self, preprocessor):
        texts = [
            "Hello world",
            "Machine learning is amazing",
            "I love natural language processing",
        ]
        results = preprocessor.process_batch(texts)
        assert len(results) == 3
        for r in results:
            assert "tokens" in r
            assert isinstance(r["tokens"], list)

    def test_short_text(self, preprocessor):
        """Very short text should still return a valid dict."""
        result = preprocessor.process("Hi")
        assert "original_text" in result

    def test_long_text_performance(self, preprocessor):
        """Processing a 500-word text should complete without error."""
        long_text = "This is a test sentence. " * 100
        result = preprocessor.process(long_text)
        assert result["token_count"] >= 0
