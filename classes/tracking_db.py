import sqlite3
from datetime import datetime
from typing import Optional, Dict, Any

class TrackingDB:
    """
    Lightweight tracking database for job runs and items.

    Tracks per-item status for any job, e.g.:
    - lightspeed_cpap_machines_to_klaviyo
    - lightspeed_cpap_trials_to_klaviyo
    - homebase_to_klaviyo

    Each row = one external item (sale, patient, order)
    """

    def __init__(self, db_path: str = "tracking.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()
    
    def _create_tables(self):
        """
        Create tables if they don't exist.

        sync_items:
          - job_type: e.g. 'lightspeed_cpap_machines_to_klaviyo'
          - source: 'lightspeed', 'homebase', 'shopify', etc.
          - external_id: receipt number, sale id, patient id, etc.
          - status: 'PENDING', 'SUCCESS', 'FAIL'
          - target_ref: e.g. Klaviyo profile ID, MYOB invoice number
          - error_message: last error if failed
        """
        cur = self.conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS sync_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_type TEXT NOT NULL,
                source TEXT NOT NULL,
                external_id TEXT NOT NULL,
                status TEXT NOT NULL,
                target_ref TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                error_message TEXT,
                UNIQUE (job_type, source, external_id)
            )
            """
        )
        self.conn.commit()

    def _now(self) -> str:
        return datetime.utcnow().isoformat(timespec="seconds")
    
    # public API

    def upsert_pending(
        self,
        job_type: str,
        source: str,
        external_id: str
    ) -> None:
        cur = self.conn.cursor()
        now = self._now()
        try:
            cur.execute(
                """
                INSERT INTO sync_items (job_type, source, external_id, status, target_ref,
                                        created_at, updated_at, error_message)
                VALUES (?, ?, ?, 'PENDING', NULL, ?, ?, NULL)
                """,
                (job_type, source, external_id, now, now)
            )
        except sqlite3.IntegrityError:
            # already exists, update timestamp
            pass
        self.conn.commit()

    def mark_success(
            self,
            job_type: str,
            source: str,
            external_id: str,
            target_ref: Optional[str] = None
    ) -> None:
        """
        Mark item as SUCCESS and optionally store target_ref (e.g. profile_id).
        """
        cur = self.conn.cursor()
        now = self._now()
        cur.execute(
            """
            UPDATE sync_items
            SET status = 'SUCCESS',
                target_ref = COALESCE(?, target_ref),
                error_message = NULL,
                updated_at = ?
            WHERE job_type = ? AND source = ? AND external_id = ?
            """,
            (target_ref, now, job_type, source, external_id),
        )
        self.conn.commit()

    def mark_failure(
            self,
            job_type: str,
            source: str,
            external_id: str,
            error_message: str
    ) -> None:
        """
        Mark item as FAIL and store the last error.
        """
        cur = self.conn.cursor()
        now = self._now()
        cur.execute(
            """
            UPDATE sync_items
            SET status = 'FAIL',
                error_message = ?,
                updated_at = ?
            WHERE job_type = ? AND source = ? AND external_id = ?
            """,
            (error_message[:500], now, job_type, source, external_id),
        )
        self.conn.commit()

    def get_item(
            self,
            job_type: str,
            source: str,
            external_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Fetch a single tracked item, or None if not found.
        """
        cur = self.conn.cursor()
        cur.execute(
            """
            SELECT *
            FROM sync_items
            WHERE job_type = ? AND source = ? AND external_id = ?
            """,
            (job_type, source, external_id),
        )
        row = cur.fetchone()
        return dict(row) if row else None
    
    def list_items(
        self,
        job_type: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
    ) -> list[Dict[str, Any]]:
        """
        Basic query helper to inspect items (for debugging / UI later).
        """
        cur = self.conn.cursor()

        query = "SELECT * FROM sync_items WHERE 1=1"
        params: list[Any] = []

        if job_type:
            query += " AND job_type = ?"
            params.append(job_type)
        if status:
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY updated_at DESC LIMIT ?"
        params.append(limit)

        cur.execute(query, params)
        rows = cur.fetchall()
        return [dict(r) for r in rows]