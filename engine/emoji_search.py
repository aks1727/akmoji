"""Dependency-free emoji search."""
import re

def search(emojis, query: str):
    terms = [term for term in re.split(r"\s+", query.casefold().strip()) if term]
    return [emoji for emoji in emojis if all(term in emoji.search_text for term in terms)]
