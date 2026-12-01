from gi.repository import Gtk
from .emoji_button import EmojiButton

class EmojiGrid(Gtk.Stack):
    def __init__(self, on_activate, on_favorite):
        super().__init__(); self._on_activate = on_activate; self._on_favorite = on_favorite
        self.grid = Gtk.FlowBox(); self.grid.set_selection_mode(Gtk.SelectionMode.NONE); self.grid.set_homogeneous(True)
        self.grid.set_min_children_per_line(7); self.grid.set_max_children_per_line(7); self.grid.set_row_spacing(4); self.grid.set_column_spacing(4)
        scroll = Gtk.ScrolledWindow(); scroll.set_vexpand(True); scroll.set_child(self.grid)
        self.empty = Gtk.Label(label="No emojis found\nTry another search."); self.empty.add_css_class("dim-label"); self.empty.set_justify(Gtk.Justification.CENTER)
        self.add_named(scroll, "grid"); self.add_named(self.empty, "empty")
    def show_emojis(self, emojis):
        while child := self.grid.get_first_child(): self.grid.remove(child)
        for emoji in emojis: self.grid.append(EmojiButton(emoji, self._on_activate, self._on_favorite))
        self.set_visible_child_name("grid" if emojis else "empty")
