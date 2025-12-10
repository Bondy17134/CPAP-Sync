import sqlite3
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum

class SyncStatus(str, Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAIL = "FAIL"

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
        self._create_tables()

    def _get_conn(self):
        # New connection for the current thread
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def __enter__(self) -> "TrackingDB":
        return self
    
    def __exit__(self, exc_type, exc_value, traceback):
        with self._get_conn() as conn:
            conn.close()

    def close(self) -> None:
        with self._get_conn() as conn:
            if conn:
                conn.close()
                conn = None
    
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
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS sync_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_type TEXT NOT NULL,
                    source TEXT NOT NULL,
                    external_id TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('PENDING', 'SUCCESS', 'FAIL')),
                    target_ref TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    error_message TEXT,
                    retry_count INTEGER DEFAULT 0,
                    last_error_code TEXT,
                    UNIQUE (job_type, source, external_id)
                )
                """
            )
            # Helpful indexes if the table grows large
            cur.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_sync_items_job_status
                ON sync_items (job_type, status)
                """
            )
            conn.commit()

    def _now(self) -> str:
        return datetime.utcnow().isoformat(timespec="seconds")
    
    # --- public API ---

    def upsert_pending(
        self,
        job_type: str,
        source: str,
        external_id: str
    ) -> None:
        now = self._now()
        with self._get_conn() as conn:
            cur = conn.cursor()
            try:
                cur.execute(
                    """
                    INSERT INTO sync_items (job_type, source, external_id, status, target_ref,
                                            created_at, updated_at, error_message, retry_count, last_error_code)
                    VALUES (?, ?, ?, ?, NULL, ?, ?, NULL, 0, NULL)
                    """,
                    (job_type, source, external_id, SyncStatus.PENDING.value ,now, now)
                )
            except sqlite3.IntegrityError:
                # already exists, update timestamp
                pass
            conn.commit()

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
        now = self._now()
        with self._get_conn() as conn:
            cur = conn.cursor()
            
            cur.execute(
                """
                UPDATE sync_items
                SET status =  ?,
                    target_ref = COALESCE(?, target_ref),
                    error_message = NULL,
                    last_error_code = NULL,
                    updated_at = ?
                WHERE job_type = ? AND source = ? AND external_id = ?
                """,
                (SyncStatus.SUCCESS.value, target_ref, now, job_type, source, external_id),
            )
            conn.commit()

    def mark_failure(
            self,
            job_type: str,
            source: str,
            external_id: str,
            error_message: str,
            error_code: Optional[str] = None,
            increment_retry: bool = True
    ) -> None:
        """
        Mark item as FAIL and store the last error.
        """
        now = self._now()
        with self._get_conn() as conn:
            cur = conn.cursor()

            if increment_retry:
                retry_update = "retry_count = retry_count + 1,"
            else:
                retry_update = ""

            query = f"""
                UPDATE sync_items
                SET status = ?,
                    {retry_update}
                    last_error_code = ?,
                    updated_at = ?,
                    error_message = ?
                WHERE job_type = ? AND source = ? AND external_id = ?
            """

            cur.execute(
                query,
                (
                    SyncStatus.FAIL.value,
                    error_code,
                    now,
                    error_message[:500],
                    job_type,
                    source,
                    external_id,
                ),
            )
            conn.commit()

    def get_item(
            self,
            job_type: str,
            source: str,
            external_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Fetch a single tracked item, or None if not found.
        """
        with self._get_conn() as conn:
            cur = conn.cursor()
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
        status: Optional[SyncStatus] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Basic query helper to inspect items (for debugging / UI later).
        """
        with self._get_conn() as conn:

            cur = conn.cursor()

            query = "SELECT * FROM sync_items WHERE 1=1"
            params: list[Any] = []

            if job_type:
                query += " AND job_type = ?"
                params.append(job_type)
            if status:
                query += " AND status = ?"
                params.append(status.value)

            query += " ORDER BY updated_at DESC LIMIT ?"
            params.append(limit)

            cur.execute(query, params)
            rows = cur.fetchall()
            return [dict(r) for r in rows]
    
    def get_pending_items(
        self,
        job_type: str,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Docstring for get_pending_items
        
        :param self: Description
        :param job_type: Description
        :type job_type: str
        :param limit: Description
        :type limit: int
        :return: Description
        :rtype: Any
        """
        return self.list_items(job_type=job_type, status=SyncStatus.PENDING, limit=limit)