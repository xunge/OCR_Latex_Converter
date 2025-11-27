"""
Core processing functions for LaTeX conversion and text normalization.
"""
import re
import unicodedata


def normalize_math_chars(text):
    """
    Converts Unicode math variables to plain characters wrapped in $...$.

    Args:
        text (str): Input text containing Unicode math characters

    Returns:
        str: Text with math characters converted to LaTeX format
    """
    def convert_char(match):
        original_text = match.group(0)
        normalized_text = unicodedata.normalize('NFKD', original_text)
        normalized_text = normalized_text.replace("−", "-")
        return f"${normalized_text}$"

    math_unicode_pattern = r'[\U0001D434-\U0001D467\U0001D6A8-\U0001D6E1\U0001D7EC-\U0001D7F6]+(?:[^\\]+)?'
    text = re.sub(math_unicode_pattern, convert_char, text)
    return text


def convert_latex(text):
    """
    Basic LaTeX conversion for mathematical expressions.

    Args:
        text (str): Input text with LaTeX expressions

    Returns:
        str: Text with LaTeX expressions converted to standard format
    """
    # Convert \[...\] to $...$
    text = re.sub(r'\\\[([\s\S]*?)\\\]', r'$\1$', text)

    # Convert \(...\) to $...$
    text = re.sub(r'\\\(([\s\S]*?)\\\)', r'$\1', text)

    # Normalize Unicode math characters
    text = normalize_math_chars(text)

    return text


def clean_text_for_processing(text):
    """
    Clean and prepare text for OCR processing.

    Args:
        text (str): Raw input text

    Returns:
        str: Cleaned text
    """
    if not text:
        return ""

    # Strip whitespace but preserve internal formatting
    text = text.strip()

    return text


def validate_text_input(text):
    """
    Validate text input for processing.

    Args:
        text (str): Input text to validate

    Returns:
        tuple: (bool, str) - (is_valid, error_message)
    """
    if not text:
        return False, "No text to process."

    if not isinstance(text, str):
        return False, "Input must be a string."

    # Check for minimum content length
    if len(text.strip()) < 1:
        return False, "Text is empty or contains only whitespace."

    return True, ""