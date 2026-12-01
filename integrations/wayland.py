"""Wayland insertion provider using uinput virtual keyboard when available, with clipboard fallback."""
import os
import queue
import threading
import time
from gi.repository import GLib
from .clipboard import copy_text
from .text_insertion import ClipboardProvider, InsertionResult

_TILING_ENV_VARS = ("SWAYSOCK", "HYPRLAND_INSTANCE_SIGNATURE")
_STOP = object()


def _can_use_uinput():
    if any(os.environ.get(var) for var in _TILING_ENV_VARS):
        return False
    if not os.access("/dev/uinput", os.W_OK):
        return False
    try:
        import evdev  # noqa: F401
        return True
    except ImportError:
        return False


class WaylandTextInsertionProvider(ClipboardProvider):
    def __init__(self, clipboard_enabled=True):
        self.clipboard_enabled = clipboard_enabled
        self._lock = threading.Lock()
        self._active_cond = threading.Condition()
        self._window_active = True
        self._busy = False
        self._uinput = None
        self._queue = queue.Queue()
        self._worker = None
        super().__init__("Copied to clipboard — paste into the active field")

    def set_window_active(self, active):
        """Track Wayland toplevel focus so Alt+Tab waits on real compositor state."""
        with self._active_cond:
            self._window_active = bool(active)
            self._active_cond.notify_all()

    def _wait_for_active(self, expected, timeout=0.35):
        deadline = time.monotonic() + timeout
        with self._active_cond:
            while self._window_active != expected:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                self._active_cond.wait(remaining)
            return True

    def is_direct_available(self):
        return _can_use_uinput()

    def get_capabilities(self):
        direct = self.is_direct_available()
        data = super().get_capabilities()
        data.update({"session": "wayland", "direct_insertion": direct, "backend": "uinput" if direct else "clipboard"})
        return data

    def prepare(self):
        """Warm up the virtual keyboard in the background so libinput registers it before the first click."""
        if not self.is_direct_available():
            return
        threading.Thread(target=self._ensure_uinput, name="akmoji-uinput-init", daemon=True).start()

    def _ensure_uinput(self):
        with self._lock:
            if self._uinput is not None:
                return True, False
            try:
                import evdev
                from evdev import ecodes as e

                self._uinput = evdev.UInput(
                    {e.EV_KEY: [e.KEY_LEFTALT, e.KEY_TAB, e.KEY_LEFTSHIFT, e.KEY_INSERT]},
                    name="AKmoji Virtual Keyboard",
                )
                return True, True
            except Exception:
                self._uinput = None
                return False, False

    def _press_combo(self, *keys):
        from evdev import ecodes as e

        ui = self._uinput
        for key in keys:
            ui.write(e.EV_KEY, key, 1)
            ui.syn()
            time.sleep(0.015)
        for key in reversed(keys):
            ui.write(e.EV_KEY, key, 0)
            ui.syn()
            time.sleep(0.015)

    def _inject_via_uinput(self):
        from evdev import ecodes as e

        ok, newly_created = self._ensure_uinput()
        if not ok:
            return InsertionResult("clipboard", "Copied to clipboard — paste into the active field")
        if newly_created:
            # Give udev/libinput time to attach the new virtual keyboard before sending keys.
            time.sleep(0.28)
        if not self._wait_for_active(True, timeout=0.35):
            return InsertionResult("clipboard", "Copied to clipboard — paste into the active field")
        with self._lock:
            if self._uinput is None:
                return InsertionResult("clipboard", "Copied to clipboard — paste into the active field")
            try:
                self._press_combo(e.KEY_LEFTALT, e.KEY_TAB)
                if not self._wait_for_active(False, timeout=0.35):
                    return InsertionResult("clipboard", "Copied to clipboard — no other window active")
                time.sleep(0.04)
                with self._active_cond:
                    still_external = not self._window_active
                if still_external:
                    self._press_combo(e.KEY_LEFTSHIFT, e.KEY_INSERT)
                    time.sleep(0.09)
                with self._active_cond:
                    need_return = not self._window_active
                if need_return:
                    self._press_combo(e.KEY_LEFTALT, e.KEY_TAB)
                    self._wait_for_active(True, timeout=0.35)
                return (
                    InsertionResult("direct", "Typed into the active application")
                    if still_external
                    else InsertionResult("clipboard", "Copied to clipboard — paste into the active field")
                )
            except OSError:
                self._close_uinput_locked()
                return InsertionResult("clipboard", "Copied to clipboard — paste into the active field")

    def _copy_on_main_thread(self, text):
        done = threading.Event()
        error_box = []

        def do_copy():
            try:
                copy_text(text)
            except RuntimeError as error:
                error_box.append(error)
            finally:
                done.set()
            return GLib.SOURCE_REMOVE

        GLib.idle_add(do_copy)
        done.wait(timeout=2.0)
        if error_box:
            raise error_box[0]

    def _ensure_worker(self):
        if self._worker is None or not self._worker.is_alive():
            self._worker = threading.Thread(target=self._worker_loop, name="akmoji-uinput-worker", daemon=True)
            self._worker.start()

    def _worker_loop(self):
        while True:
            item = self._queue.get()
            if item is _STOP:
                self._queue.task_done()
                return
            text, already_copied, on_done = item
            self._busy = True
            try:
                if not already_copied:
                    self._wait_for_active(True, timeout=0.35)
                    self._copy_on_main_thread(text)
                time.sleep(0.025)
                result = self._inject_via_uinput()
                time.sleep(0.04)
            except RuntimeError as error:
                result = InsertionResult("unavailable", str(error))
            finally:
                self._busy = False
                self._queue.task_done()
            GLib.idle_add(on_done, result)

    def insert_text_async(self, text, on_done):
        """Queue clipboard copy + compositor-synchronized switch/paste so continuous clicks stay accurate."""
        if not self.is_direct_available():
            try:
                copy_text(text)
                on_done(InsertionResult("clipboard", "Copied to clipboard — paste into the active field"))
            except RuntimeError as error:
                on_done(InsertionResult("unavailable", str(error)))
            return
        already_copied = False
        if not self._busy and self._queue.empty():
            try:
                copy_text(text)
                already_copied = True
            except RuntimeError as error:
                on_done(InsertionResult("unavailable", str(error)))
                return
        self._ensure_worker()
        self._queue.put((text, already_copied, on_done))

    def insert_text(self, text):
        return super().insert_text(text) if self.clipboard_enabled else InsertionResult("unavailable", self.reason)

    def _close_uinput_locked(self):
        if self._uinput is not None:
            try:
                self._uinput.close()
            except OSError:
                pass
            self._uinput = None

    def close(self):
        if self._worker is not None and self._worker.is_alive():
            self._queue.put(_STOP)
            self._worker.join(timeout=1.0)
        with self._lock:
            self._close_uinput_locked()
