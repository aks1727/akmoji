"""SQLite-backed recents, favorites and preferences."""
import sqlite3
from pathlib import Path

class HistoryStore:
    def __init__(self, path=None):
        path = Path(path) if path else Path.home() / ".local/share/akmoji/akmoji.db"
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path); self.connection.row_factory = sqlite3.Row
        self.connection.executescript("""
          CREATE TABLE IF NOT EXISTS emoji_usage (emoji TEXT PRIMARY KEY, use_count INTEGER NOT NULL DEFAULT 0, last_used INTEGER NOT NULL DEFAULT (unixepoch()), favorite INTEGER NOT NULL DEFAULT 0);
          CREATE TABLE IF NOT EXISTS preferences (key TEXT PRIMARY KEY, value TEXT NOT NULL);
          CREATE INDEX IF NOT EXISTS usage_recent ON emoji_usage(last_used DESC);
        """)
    def record_use(self, emoji):
        self.connection.execute("INSERT INTO emoji_usage(emoji,use_count,last_used) VALUES (?,1,unixepoch()) ON CONFLICT(emoji) DO UPDATE SET use_count=use_count+1,last_used=unixepoch()", (emoji,)); self.connection.commit()
    def recent(self, limit=42): return [r[0] for r in self.connection.execute("SELECT emoji FROM emoji_usage ORDER BY last_used DESC, use_count DESC LIMIT ?", (limit,))]
    def favorites(self): return [r[0] for r in self.connection.execute("SELECT emoji FROM emoji_usage WHERE favorite=1 ORDER BY last_used DESC")]
    def set_favorite(self, emoji, enabled):
        self.connection.execute("INSERT INTO emoji_usage(emoji,favorite) VALUES (?,?) ON CONFLICT(emoji) DO UPDATE SET favorite=excluded.favorite", (emoji, int(enabled))); self.connection.commit()
    def is_favorite(self, emoji):
        row = self.connection.execute("SELECT favorite FROM emoji_usage WHERE emoji=?", (emoji,)).fetchone(); return bool(row and row[0])
    def clear_history(self): self.connection.execute("DELETE FROM emoji_usage WHERE favorite=0"); self.connection.commit()
    def get_preference(self, key, default=None):
        row = self.connection.execute("SELECT value FROM preferences WHERE key=?", (key,)).fetchone(); return row[0] if row else default
    def set_preference(self, key, value):
        self.connection.execute("INSERT INTO preferences VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value))); self.connection.commit()
