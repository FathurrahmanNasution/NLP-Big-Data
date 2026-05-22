"""
Intent definitions and taxonomy for the chatbot.
Maps the 150 intents from the clinc_oos dataset into broader categories
or just provides a structured way to handle them.
"""

INTENT_CATEGORIES = {
    "greeting": ["greeting", "hello", "hi", "hey"],
    "farewell": ["goodbye", "bye", "see_you"],
    "question": ["what_is", "who_is", "how_to", "where_is"],
    "command": ["tell_me", "do_this", "execute"],
    "statement": ["statement", "fact"],
    "out_of_scope": ["oos", "out_of_scope"]
}

def get_broad_category(intent_label: str) -> str:
    """
    Given a specific intent from clinc_oos, map it to a broad category
    if needed for response generation rules.
    """
    for category, intents in INTENT_CATEGORIES.items():
        if intent_label in intents:
            return category
    return "other"
