import gi
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk


def copy_text(text):
    display = Gdk.Display.get_default()
    if not display:
        raise RuntimeError("No graphical display available")
    display.get_clipboard().set(text)
    if hasattr(display, "get_primary_clipboard"):
        display.get_primary_clipboard().set(text)
