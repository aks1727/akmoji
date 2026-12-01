from gi.repository import Gtk

class EmojiButton(Gtk.Button):
    def __init__(self, emoji, on_activate, on_favorite):
        super().__init__(label=emoji.character)
        self.emoji = emoji; self.on_favorite = on_favorite
        self.set_tooltip_text(emoji.name); self.add_css_class("flat"); self.add_css_class("emoji-button")
        self.set_size_request(44, 44); self.connect("clicked", lambda *_: on_activate(emoji))
        click = Gtk.GestureClick.new(); click.set_button(3); click.connect("pressed", lambda *_: on_favorite(emoji)); self.add_controller(click)
