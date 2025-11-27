import sqlite3
from datetime import datetime
from contextlib import contextmanager
from typing import Optional, List, Dict, Any

class DBJobTrackers:
    """
    each row = 1 item (e.g. one sale being psuhed to klaviyo)
    """

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._ensure_schema()

    @contextmanager
    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _ensure_schema(self):
        # Create table and indexes if they do not exist
        with self._get_conn() as conn:
            cur = conn.cursor()
            conn.execute("""
                CREATE TABLE IF NOT EXISTS job_trackers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_type TEXT NOT NULL,
                    external_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    last_updated TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(job_type, external_id)
                )
            """)