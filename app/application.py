import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk
from database.history import HistoryStore
from engine.emoji_loader import EmojiLoader
from integrations.font_detection import EmojiFontDetector
from integrations.text_insertion import get_insertion_provider
from .window import AKmojiWindow


class AKmojiApplication(Adw.Application):
    def __init__(self):
        super().__init__(application_id="io.github.aks1727.AKmoji")

    def do_startup(self):
        Adw.Application.do_startup(self)
        self.loader = EmojiLoader()
        self.emojis = self.loader.load()
        self.history = HistoryStore()
        self.insertion = get_insertion_provider()
        if hasattr(self.insertion, "prepare"):
            self.insertion.prepare()
        self.fonts = EmojiFontDetector()
        self.emoji_font = self.fonts.detect()
        css = Gtk.CssProvider()
        css.load_from_data(b".emoji-button { font-size: 24px; padding: 3px; }")
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(display, css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def do_shutdown(self):
        if hasattr(self, "insertion") and hasattr(self.insertion, "close"):
            self.insertion.close()
        Adw.Application.do_shutdown(self)

    def do_activate(self):
        window = self.props.active_window
        if not window:
            self.insertion.capture_focus()
            window = AKmojiWindow(
                self.emojis,
                self.history,
                self.insertion,
                self.loader.metadata,
                self.emoji_font,
                application=self,
            )
        elif not window.is_active():
            # Re-activating the floating picker from another app should target that app.
            self.insertion.capture_focus()
        window.present()


def main():
    return AKmojiApplication().run()
