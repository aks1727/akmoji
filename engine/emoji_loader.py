"""Extract and categorize emojis directly from the system emoji dictionary."""
from __future__ import annotations
import os
from dataclasses import dataclass
from pathlib import Path
from .emoji_categories import GROUP_TO_CATEGORY

SYSTEM_EMOJI_DICT = Path("/usr/share/ibus/dicts/emoji-en.dict")
_SKIN_TONES = frozenset("\U0001F3FB\U0001F3FC\U0001F3FD\U0001F3FE\U0001F3FF")


@dataclass(frozen=True)
class Emoji:
    character: str
    name: str
    keywords: tuple[str, ...]
    category: str
    tones: tuple[str, ...] = ()

    @property
    def search_text(self):
        return " ".join((self.character, self.name, *self.keywords)).casefold()


def _system_dict_candidates():
    lang = (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "").split(".")[0]
    candidates = []
    if lang:
        candidates.append(SYSTEM_EMOJI_DICT.with_name(f"emoji-{lang}.dict"))
        short = lang.split("_")[0]
        if short and short != lang:
            candidates.append(SYSTEM_EMOJI_DICT.with_name(f"emoji-{short}.dict"))
    candidates.append(SYSTEM_EMOJI_DICT)
    return list(dict.fromkeys(candidates))


def load_system_emojis(dict_path=None):
    """Extract and categorize emojis directly from the installed Linux IBus emoji dictionary."""
    try:
        import gi

        gi.require_version("IBus", "1.0")
        from gi.repository import IBus
    except (ImportError, ValueError):
        return None

    paths = [Path(dict_path)] if dict_path else _system_dict_candidates()
    target = next((p for p in paths if p.is_file()), None)
    if target is None:
        return None

    entries = IBus.EmojiData.load(str(target))
    if not entries:
        return None

    by_char = {}
    tones_by_base = {}
    for item in entries:
        raw_cat = (item.get_category() or "").strip()
        if not raw_cat or raw_cat.casefold() == "component":
            continue
        char = item.get_emoji()
        if not char:
            continue
        if any(ch in _SKIN_TONES for ch in char):
            # Attach single-tone variants onto their base emoji rather than flooding the grid.
            if sum(1 for ch in char if ch in _SKIN_TONES) == 1:
                base = "".join(ch for ch in char if ch not in _SKIN_TONES)
                tones_by_base.setdefault(base, []).append(char)
            continue
        if char in by_char:
            continue
        category = GROUP_TO_CATEGORY.get(raw_cat.casefold(), "symbols")
        name = (item.get_description() or char).strip()
        keywords = tuple(dict.fromkeys((*(item.get_annotations() or ()), *name.split())))
        by_char[char] = (char, name, keywords, category)

    if len(by_char) < 20:
        return None

    return [
        Emoji(char, name, keywords, category, tuple(dict.fromkeys(tones_by_base.get(char, ()))))
        for char, name, keywords, category in by_char.values()
    ]


class EmojiLoader:
    def __init__(self, dict_path=None):
        self.dict_path = dict_path
        self.metadata = {}

    def load(self):
        emojis = load_system_emojis(self.dict_path)
        if not emojis:
            raise RuntimeError("No valid system IBus emoji dictionary is available")
        self.metadata = {"source": "system", "entry_count": len(emojis)}
        return emojis
