"""Persistencia en SQLite: dispositivos, historial y notificaciones."""
import json
import sqlite3
import threading
from datetime import datetime
from .catalog import DEFAULT_DEVICES, TYPE_CATALOG

SCHEMA = """
CREATE TABLE IF NOT EXISTS devices (
    id     TEXT PRIMARY KEY,
    tipo   TEXT NOT NULL,
    estado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS history (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    ts      TEXT NOT NULL,
    source  TEXT NOT NULL,
    ok      INTEGER NOT NULL,
    summary TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notifications (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    ts      TEXT NOT NULL,
    message TEXT NOT NULL
);
"""


def _now():
    return datetime.now().isoformat(timespec="seconds")


class Store:
    def __init__(self, path=":memory:"):
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self._lock:
            self._conn.executescript(SCHEMA)
            tipos = {r[0] for r in self._conn.execute("SELECT DISTINCT tipo FROM devices")}
            if not tipos or not tipos <= set(TYPE_CATALOG):     # vacía o creada con un catálogo anterior (p. ej. LED)
                self._conn.execute("DELETE FROM devices")
                self._seed()

    def _seed(self):
        self._conn.executemany("INSERT INTO devices VALUES (?,?,?)", DEFAULT_DEVICES)
        self._conn.commit()

    def reset(self):
        with self._lock:
            self._conn.executescript("DELETE FROM devices; DELETE FROM history; DELETE FROM notifications;")
            self._seed()

    # --- dispositivos ---
    def list_devices(self):
        with self._lock:
            rows = self._conn.execute("SELECT id, tipo, estado FROM devices ORDER BY rowid").fetchall()
        return [dict(r) for r in rows]

    def get_device(self, ident):
        with self._lock:
            r = self._conn.execute("SELECT id, tipo, estado FROM devices WHERE id=?", (ident,)).fetchone()
        return dict(r) if r else None

    def set_state(self, ident, estado):
        with self._lock:
            self._conn.execute("UPDATE devices SET estado=? WHERE id=?", (estado, ident))
            self._conn.commit()

    # --- historial y notificaciones ---
    def add_history(self, source, ok, summary):
        with self._lock:
            self._conn.execute("INSERT INTO history (ts, source, ok, summary) VALUES (?,?,?,?)",
                               (_now(), source, int(ok), json.dumps(summary, ensure_ascii=False)))
            self._conn.commit()

    def list_history(self, limit=50):
        with self._lock:
            rows = self._conn.execute("SELECT * FROM history ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [{"id": r["id"], "ts": r["ts"], "source": r["source"], "ok": bool(r["ok"]),
                 "summary": json.loads(r["summary"])} for r in rows]

    def add_notification(self, message):
        with self._lock:
            self._conn.execute("INSERT INTO notifications (ts, message) VALUES (?,?)", (_now(), message))
            self._conn.commit()

    def list_notifications(self, limit=50):
        with self._lock:
            rows = self._conn.execute("SELECT * FROM notifications ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]
