from gi.repository import Gtk

class SearchBar(Gtk.SearchEntry):
    def __init__(self, changed):
        super().__init__(); self.set_placeholder_text("Search emojis"); self.set_hexpand(True); self.connect("search-changed", lambda entry: changed(entry.get_text()))
