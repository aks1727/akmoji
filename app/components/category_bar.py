from gi.repository import Gtk

class CategoryBar(Gtk.Box):
    def __init__(self, categories, changed):
        super().__init__(spacing=2, homogeneous=True); self.buttons = {}
        for category in categories:
            button = Gtk.ToggleButton(label=category.icon); button.set_tooltip_text(category.title); button.add_css_class("flat")
            button.connect("toggled", self._toggle, category.id, changed); self.append(button); self.buttons[category.id] = button
        self.buttons["recent"].set_active(True)
    def _toggle(self, button, category_id, changed):
        if not button.get_active(): return
        for other_id, other in self.buttons.items():
            if other_id != category_id: other.set_active(False)
        changed(category_id)
    def select(self, category_id): self.buttons[category_id].set_active(True)
