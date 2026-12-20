"""
Text preprocessing script for topic modeling.
Contains functions for each recommended preprocessing operation.
"""
import re
import unicodedata

from tmlib.preprocessing_utils import spacy_tagging

def preprocess_french_pdf_for_bertopic(text: str) -> str:
    # NFKC handles 90% of issues
    text = unicodedata.normalize('NFKC', text)
    
    # Clean up PDF artifacts
    text = text.replace('\u200B', '')
    text = text.replace('\u200C', '')
    text = text.replace('\u200D', '')
    text = text.replace('\uFEFF', '')
    text = text.replace('\u00A0', ' ')
    text = text.replace('\u202F', ' ')
    text = text.replace('\u00AD', '')
    
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text)

    return text.strip()


# def normalize_whitespace(text: str) -> str:
#     """
#     Replace two or more subsequent whitespaces with a single space and remove trailing whitespaces.
#     """
#     text = re.sub(r'\s{2,}', ' ', text)
#     return text.strip()

# def normalize_breakline(text: str) -> str:
#     """
#     Remove any one or two consecutive breaklines. 3 or more subsequent breaklines become one breakline.
#     """
#     # Remove single and double newlines
#     text = re.sub(r'\n{1,2}', ' ', text)

#     return text


def filter_proper_nouns(nlp, text: str) -> str:
    """
    Remove proper nouns (PROPN) from text using spaCy POS tagging.

    Args:
        text: Input text string

    Returns:
        Text with proper nouns removed

    Raises:
        ImportError: If spaCy is not available
        OSError: If French language model is not installed
    """
    # Process text and filter out proper nouns
    print(f"Tagging {len(text)} characters")
    docs = spacy_tagging(text, nlp)

    # Use list to collect tokens (more memory efficient than string concatenation)
    result_parts = []

    for doc in docs:
        for token in doc:
            if token.pos_ != "PROPN":
                result_parts.append(token.text_with_ws)
            elif token.whitespace_:
                # If we're removing a proper noun that had whitespace, preserve spacing
                result_parts.append(" ")

    del docs

    # Join once at the end (much more memory efficient)
    return "".join(result_parts).strip()

def normalize_punctuation(text):
    text = re.sub(r'\.{3,}', '.', text)  # Multiple dots to three dots
    text = text.replace(". . .", ".")
    text = text.replace(". , ", ". ")
    text = text.replace(", , ,", ",")
    text = text.replace(", ,", ",")
    return text