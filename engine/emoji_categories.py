"""Stable category identifiers shared by the system emoji loader and UI."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    id: str
    title: str
    icon: str


CATEGORIES = (
    Category("recent", "Recently used", "🕘"),
    Category("smileys", "Smileys & emotion", "😊"),
    Category("people", "People & body", "👋"),
    Category("animals", "Animals & nature", "🐻"),
    Category("food", "Food & drink", "🍔"),
    Category("travel", "Travel & places", "🚗"),
    Category("activities", "Activities", "⚽"),
    Category("objects", "Objects", "💡"),
    Category("symbols", "Symbols", "💟"),
    Category("flags", "Flags", "🏳️"),
    Category("favorites", "Favorites", "★"),
)

GROUP_TO_CATEGORY = {
    "smileys & emotion": "smileys",
    "smileys-emotion": "smileys",
    "people & body": "people",
    "people-body": "people",
    "component": "people",
    "animals & nature": "animals",
    "animals-nature": "animals",
    "food & drink": "food",
    "food-drink": "food",
    "travel & places": "travel",
    "travel-places": "travel",
    "activities": "activities",
    "objects": "objects",
    "symbols": "symbols",
    "flags": "flags",
}
