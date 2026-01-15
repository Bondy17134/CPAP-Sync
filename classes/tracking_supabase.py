from supabase import create_client, Client
from datetime import datetime 
from typing import Optional, Dict, Any, List
from enum import Enum

class SyncStatus(str, Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAIL = "FAIL"

class SupabaseTrackingDB:
    """
    Tracking DB implementation backed by Supabase table `sync_items`.

    Table columns (Supabase):
      id           INT8 (PK, autoincrement)
      job_type     TEXT
      source       TEXT
      external_id  TEXT
      status       TEXT  ('PENDING', 'SUCCESS', 'FAIL')
      target_ref   TEXT  (e.g. Klaviyo profile id)
      created_at   TIMESTAMP (default now() in Supabase is fine)
      updated_at   TIMESTAMP
      error_message TEXT
      retry_count   INT8
      last_error_code TEXT

    And a UNIQUE constraint on (job_type, source, external_id).
    """
    def __init__(self, url: str, api_key: str, table: str = "sync_items"):
        self.supabase: Client = create_client(url, api_key)
        self.table = table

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
        payload = {
            "job_type": job_type,
            "source": source,
            "external_id": external_id,
            "status": SyncStatus.PENDING.value,
            "created_at": now,
            "updated_at": now,
            "error_message": None,
            "retry_count": 0,
            "last_error_code": None
        }

        try:
            self.supabase.table(self.table).upsert(
                payload,
                on_conflict="job_type,source,external_id"
            ).execute()
        except Exception as e:
            raise Exception(f"Supabase upsert_pending error: {str(e)}")

    def mark_success(
            self,
            job_type: str,
            source: str,
            external_id: str,
            target_ref: Optional[str] = None
    ) -> None:
        """
        Mark item as SUCCESS and optionally store target_ref (e.g. profile_id).
        Uses upsert to create record if it doesn't exist.
        """
        now = self._now()

        payload = {
            "job_type": job_type,
            "source": source,
            "external_id": external_id,
            "status": SyncStatus.SUCCESS.value,
            "updated_at": now,
            "error_message": None,
            "last_error_code": None,
            "retry_count": 0
        }

        # Add created_at for new records
        payload["created_at"] = now

        if target_ref is not None:
            payload["target_ref"] = target_ref

        try:
            self.supabase.table(self.table).upsert(
                payload,
                on_conflict="job_type,source,external_id"
            ).execute()
        except Exception as e:
            raise Exception(f"Supabase mark_success error: {str(e)}")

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

        retry_count = 0
        try:
            select_resp = (
                self.supabase
                .table(self.table)
                .select("retry_count")
                .eq("job_type", job_type)
                .eq("source", source)
                .eq("external_id", external_id)
                .single()
                .execute()
            )
            if select_resp.data:
                retry_count = select_resp.data.get("retry_count", 0)
        except Exception:
            # If item doesn't exist yet, retry_count stays 0
            pass

        if increment_retry:
            retry_count += 1

        payload = {
            "job_type": job_type,
            "source": source,
            "external_id": external_id,
            "status": SyncStatus.FAIL.value,
            "updated_at": now,
            "created_at": now,  # For new records
            "error_message": error_message[:500],
            "last_error_code": error_code,
            "retry_count": retry_count
        }

        try:
            self.supabase.table(self.table).upsert(
                payload,
                on_conflict="job_type,source,external_id"
            ).execute()
        except Exception as e:
            raise Exception(f"Supabase mark_failure error: {str(e)}")

    def get_item(
            self,
            job_type: str,
            source: str,
            external_id: str
    ) -> Optional[Dict[str, Any]]:
        try:
            resp = (
                self.supabase
                .table(self.table)
                .select("*")
                .eq("job_type", job_type)
                .eq("source", source)
                .eq("external_id", external_id)
                .single()
                .execute()
            )
            return resp.data
        except Exception as e:
            # Item not found or other error
            return None

    def list_items(
        self,
        job_type: Optional[str] = None,
        status: Optional[SyncStatus] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:

        try:
            query = self.supabase.table(self.table).select("*")

            if job_type:
                query = query.eq("job_type", job_type)
            if status:
                query = query.eq("status", status.value)

            resp = query.order("updated_at", desc=True).limit(limit).execute()

            return resp.data or []
        except Exception as e:
            print(f"list_items error: {e}")
            return []
    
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

