"""X11 insertion using xdotool's synchronous focus APIs.

``windowactivate --sync`` removes the need for arbitrary focus delays. Text is
pasted after activation because synthetic Unicode key events corrupt complex
emoji sequences on many X11 clients.
"""
import shutil
import subprocess
from .clipboard import copy_text
from .text_insertion import InsertionResult, TextInsertionProvider

TERMINAL_WM_CLASSES = frozenset({
    "alacritty",
    "foot",
    "ghostty",
    "gnome-terminal-server",
    "kitty",
    "konsole",
    "lxterminal",
    "mate-terminal",
    "qterminal",
    "roxterm",
    "sakura",
    "st",
    "st-256color",
    "terminator",
    "tilix",
    "urxvt",
    "wezterm",
    "xfce4-terminal",
    "xterm",
})


def keep_window_above(window_id):
    """Ask the X11 window manager to keep a mapped window above other windows."""
    try:
        from Xlib import X, display
        from Xlib.protocol import event

        dpy = display.Display()
        try:
            root = dpy.screen().root
            win = dpy.create_resource_object("window", int(window_id))
            wm_state = dpy.intern_atom("_NET_WM_STATE")
            above = dpy.intern_atom("_NET_WM_STATE_ABOVE")
            msg = event.ClientMessage(
                window=win,
                client_type=wm_state,
                data=(32, [1, above, 0, 1, 0]),
            )
            root.send_event(msg, event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask)
            dpy.flush()
            return True
        finally:
            dpy.close()
    except Exception:
        return False


class X11TextInsertionProvider(TextInsertionProvider):
    def __init__(self, clipboard_enabled=True):
        self.clipboard_enabled = clipboard_enabled
        self.target_window = None
        self.own_window = None

    def set_own_window(self, window_id):
        """Record AKmoji's own X11 window ID so focus capture ignores it."""
        self.own_window = str(window_id) if window_id is not None else None
        if self.target_window == self.own_window:
            self.target_window = None

    def is_available(self):
        return shutil.which("xdotool") is not None

    def get_capabilities(self):
        return {
            "direct_insertion": self.is_available(),
            "clipboard_fallback": self.clipboard_enabled,
            "focus_capture": self.is_available(),
            "backend": "xdotool",
        }

    def _run(self, *args):
        return subprocess.run(
            ["xdotool", *args],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=3,
        )

    def capture_focus(self):
        if not self.is_available():
            return False
        try:
            target = self._run("getactivewindow").stdout.strip()
            if target.isdigit() and target != self.own_window:
                self.target_window = target
                return True
            return False
        except (subprocess.SubprocessError, OSError):
            return False

    def _paste_shortcut(self, window_id):
        try:
            wm_class = self._run("getwindowclassname", window_id).stdout.strip().casefold()
            if wm_class in TERMINAL_WM_CLASSES or "terminal" in wm_class:
                return "ctrl+shift+v"
        except (subprocess.SubprocessError, OSError):
            pass
        return "ctrl+v"

    def insert_text(self, text):
        if not self.target_window:
            self.capture_focus()
        if not self.target_window:
            return self._clipboard_or_failure(text, "Could not identify the previously focused X11 window")
        try:
            copy_text(text)
            shortcut = self._paste_shortcut(self.target_window)
            self._run("windowactivate", "--sync", self.target_window)
            self._run("key", "--clearmodifiers", shortcut)
            return InsertionResult("direct", "Inserted into the active application")
        except (subprocess.SubprocessError, OSError, RuntimeError):
            return self._clipboard_or_failure(text, "Direct X11 insertion failed")

    def _clipboard_or_failure(self, text, message):
        if self.clipboard_enabled:
            try:
                copy_text(text)
                return InsertionResult("clipboard", f"{message}; copied to clipboard")
            except RuntimeError:
                pass
        return InsertionResult("unavailable", message)
