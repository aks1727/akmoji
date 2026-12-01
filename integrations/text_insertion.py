"""Desktop-neutral contract for inserting text into the previously focused app."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
import os
from .clipboard import copy_text

@dataclass(frozen=True)
class InsertionResult:
    mode: str  # direct, clipboard, or unavailable
    message: str
class TextInsertionProvider(ABC):
    @abstractmethod
    def is_available(self): pass
    @abstractmethod
    def get_capabilities(self): pass
    @abstractmethod
    def capture_focus(self): pass
    @abstractmethod
    def insert_text(self, text): pass
class ClipboardProvider(TextInsertionProvider):
    def __init__(self, reason): self.reason = reason
    def is_available(self): return True
    def capture_focus(self): return False
    def get_capabilities(self): return {"direct_insertion": False, "clipboard_fallback": True, "reason": self.reason}
    def insert_text(self, text):
        try:
            copy_text(text); return InsertionResult("clipboard", "Copied to clipboard — paste into the active field")
        except RuntimeError as error: return InsertionResult("unavailable", str(error))

def get_session_type():
    return os.environ.get("XDG_SESSION_TYPE", "").casefold() or ("wayland" if os.environ.get("WAYLAND_DISPLAY") else "x11" if os.environ.get("DISPLAY") else "unknown")
def get_insertion_provider(clipboard_enabled=True):
    session = get_session_type()
    if session == "x11":
        from .x11 import X11TextInsertionProvider
        provider = X11TextInsertionProvider(clipboard_enabled)
        if provider.is_available(): return provider
        return ClipboardProvider("X11 direct insertion requires xdotool; it is not installed.")
    if session == "wayland":
        from .wayland import WaylandTextInsertionProvider
        return WaylandTextInsertionProvider(clipboard_enabled)
    return ClipboardProvider("The current desktop session type is not supported for direct insertion.")
