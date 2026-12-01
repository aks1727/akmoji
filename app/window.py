from gi.repository import Adw, GLib, Gtk
from app.components.category_bar import CategoryBar
from app.components.emoji_grid import EmojiGrid
from app.components.search_bar import SearchBar
from engine.emoji_categories import CATEGORIES
from engine.emoji_search import search
from integrations.x11 import keep_window_above


class AKmojiWindow(Adw.ApplicationWindow):
    def __init__(self, emojis, history, insertion, metadata, emoji_font, **kwargs):
        super().__init__(**kwargs)
        self.emojis = emojis
        self.by_char = {e.character: e for e in emojis}
        self.history = history
        self.insertion = insertion
        self.category = "recent"
        self._active_toast = None
        self._inserting = False
        self._pending_insertions = 0
        self._keep_above_active = False
        self._focus_timer_id = None

        self.set_title("AKmoji")
        self.set_default_size(390, 510)
        self.set_resizable(False)

        self.overlay = Adw.ToastOverlay()
        self.set_content(self.overlay)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        root.set_margin_top(10)
        root.set_margin_bottom(10)
        root.set_margin_start(12)
        root.set_margin_end(12)
        self.overlay.set_child(root)

        header = Adw.HeaderBar()
        version = metadata.get("unicode_version")
        title_text = f"AKmoji · Unicode {version}" if version else "AKmoji"
        header.set_title_widget(Gtk.Label(label=title_text))
        root.append(header)

        if not emoji_font.available:
            font_note = Gtk.Label(label="No emoji font detected — rendering depends on your system fallback.")
            font_note.add_css_class("warning")
            font_note.set_wrap(True)
            root.append(font_note)

        self.search = SearchBar(self.on_search)
        root.append(self.search)
        self.grid = EmojiGrid(self.activate_emoji, self.toggle_favorite)
        root.append(self.grid)
        self.categories = CategoryBar(CATEGORIES, self.set_category)
        root.append(self.categories)

        self.connect("map", self._on_map)
        self.connect("notify::is-active", self._on_active_changed)
        self.connect("close-request", self._on_close_request)
        self.refresh()

    def _on_map(self, *_args):
        surface = self.get_surface()
        if surface is not None and hasattr(surface, "get_xid"):
            xid = surface.get_xid()
            if hasattr(self.insertion, "set_own_window"):
                self.insertion.set_own_window(xid)
            self._keep_above_active = keep_window_above(xid)

    def _on_active_changed(self, *_args):
        active = self.is_active()
        if hasattr(self.insertion, "set_window_active"):
            self.insertion.set_window_active(active)
        if active or self._inserting or not self.get_visible():
            return
        if self._focus_timer_id is not None:
            GLib.source_remove(self._focus_timer_id)
        self._focus_timer_id = GLib.timeout_add(120, self._capture_external_focus)

    def _capture_external_focus(self):
        self._focus_timer_id = None
        self.insertion.capture_focus()
        return GLib.SOURCE_REMOVE

    def _on_close_request(self, *_args):
        if self._focus_timer_id is not None:
            GLib.source_remove(self._focus_timer_id)
            self._focus_timer_id = None
        return False

    def _show_toast(self, message):
        if self._active_toast is not None:
            self._active_toast.dismiss()
        toast = Adw.Toast.new(message)
        toast.set_timeout(2)
        toast.connect("dismissed", self._on_toast_dismissed)
        self._active_toast = toast
        self.overlay.add_toast(toast)

    def _on_toast_dismissed(self, toast):
        if self._active_toast is toast:
            self._active_toast = None

    def visible_emojis(self):
        query = self.search.get_text()
        if query:
            return search(self.emojis, query)
        if self.category == "recent":
            return [self.by_char[x] for x in self.history.recent() if x in self.by_char]
        if self.category == "favorites":
            return [self.by_char[x] for x in self.history.favorites() if x in self.by_char]
        return [e for e in self.emojis if e.category == self.category]

    def refresh(self):
        self.grid.show_emojis(self.visible_emojis())

    def on_search(self, _query):
        self.refresh()

    def set_category(self, category):
        self.category = category
        self.search.set_text("")
        self.refresh()

    def activate_emoji(self, emoji):
        self.history.record_use(emoji.character)
        # Keep focus off the search entry so synthetic paste never targets it.
        if self.get_focus() is not None:
            self.set_focus(None)
        self._pending_insertions += 1
        self._inserting = True

        def finish(result):
            self._pending_insertions = max(0, self._pending_insertions - 1)
            self._inserting = self._pending_insertions > 0
            if result.mode == "direct" and not self._keep_above_active and self.get_surface() is not None and hasattr(self.get_surface(), "get_xid"):
                self.present()
            self._show_toast(f"{emoji.character} · {result.message}")

        if hasattr(self.insertion, "insert_text_async"):
            self.insertion.insert_text_async(emoji.character, finish)
            return
        try:
            result = self.insertion.insert_text(emoji.character)
        except Exception:
            self._pending_insertions = max(0, self._pending_insertions - 1)
            self._inserting = self._pending_insertions > 0
            raise
        finish(result)

    def toggle_favorite(self, emoji):
        favorite = not self.history.is_favorite(emoji.character)
        self.history.set_favorite(emoji.character, favorite)
        self._show_toast("Added to favorites" if favorite else "Removed from favorites")
        self.refresh()
