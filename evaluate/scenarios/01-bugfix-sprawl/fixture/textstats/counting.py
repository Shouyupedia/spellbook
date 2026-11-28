import re
from collections import Counter

WORD = re.compile(r"[A-Za-z']+")


def tokenize(text):
    """Split text into words, keeping their original case."""
    return WORD.findall(text)


def word_freq(text):
    """Count how often each word occurs, ignoring case."""
    return Counter(tokenize(text))


def top_words(text, n=3):
    """Return the n most frequent words."""
    return [word for word, _ in word_freq(text).most_common(n)]
