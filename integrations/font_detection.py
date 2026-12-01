"""Fontconfig-based detection without bundling or filtering emoji data."""
from dataclasses import dataclass
import shutil
import subprocess
@dataclass(frozen=True)
class EmojiFontInfo:
    available: bool
    preferred: str | None
    available_fonts: tuple[str, ...]
class EmojiFontDetector:
    def __init__(self): self._last = None
    def detect(self):
        if not shutil.which("fc-match"): return EmojiFontInfo(False, None, ())
        try:
            preferred = subprocess.run(["fc-match", "--format=%{family}", "emoji"], capture_output=True, text=True, timeout=2).stdout.strip() or None
            listing = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, timeout=3).stdout.splitlines()
            fonts = tuple(dict.fromkeys(font.strip() for font in listing if "emoji" in font.casefold()))
            self._last = EmojiFontInfo(bool(preferred or fonts), preferred, fonts); return self._last
        except OSError: return EmojiFontInfo(False, None, ())
    def has_changed(self):
        previous, current = self._last, self.detect(); return previous is not None and previous != current
