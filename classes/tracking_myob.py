"""
MYOB Sync Tracking Module
Tracks MYOB invoice sync status in Supabase
"""
from typing import Optional
from classes.tracking_supabase import SupabaseTrackingDB, SyncStatus
import logging

logger = logging.getLogger(__name__)


class MYOBSyncTracker:
    """
    Wrapper for tracking MYOB sync operations in Supabase

    Tracks:
    - Invoice posting status
    - Payment posting status
    - Customer creation/updates
    - Errors and retry counts
    """

    def __init__(self, supabase_url: str, supabase_key: str):
        """
        Initialize MYOB sync tracker

        Args:
            supabase_url: Supabase project URL
            supabase_key: Supabase API key
        """
        self.db = SupabaseTrackingDB(supabase_url, supabase_key, table="sync_items")
        self.job_type = "MYOB_SYNC"
        self.source = "LIGHTSPEED"

    def mark_invoice_pending(self, sale_id: str) -> None:
        """
        Mark a Lightspeed sale as pending MYOB sync

        Args:
            sale_id: Lightspeed sale ID
        """
        try:
            self.db.upsert_pending(
                job_type=self.job_type,
                source=self.source,
                external_id=sale_id
            )
            logger.debug(f"Marked sale {sale_id} as PENDING in Supabase")
        except Exception as e:
            logger.warning(f"Failed to mark sale {sale_id} as pending: {e}")

    def mark_invoice_success(self, sale_id: str, myob_invoice_ref: Optional[str] = None) -> None:
        """
        Mark a sale as successfully synced to MYOB

        Args:
            sale_id: Lightspeed sale ID
            myob_invoice_ref: MYOB invoice reference number (optional)
        """
        try:
            self.db.mark_success(
                job_type=self.job_type,
                source=self.source,
                external_id=sale_id,
                target_ref=myob_invoice_ref
            )
            logger.info(f"[SUCCESS] Sale {sale_id} marked as SUCCESS (MYOB Ref: {myob_invoice_ref})")
        except Exception as e:
            logger.warning(f"Failed to mark sale {sale_id} as success: {e}")

    def mark_invoice_failed(
        self,
        sale_id: str,
        error_message: str,
        error_code: Optional[str] = None
    ) -> None:
        """
        Mark a sale as failed during MYOB sync

        Args:
            sale_id: Lightspeed sale ID
            error_message: Error description
            error_code: Optional error code
        """
        try:
            self.db.mark_failure(
                job_type=self.job_type,
                source=self.source,
                external_id=sale_id,
                error_message=error_message,
                error_code=error_code,
                increment_retry=True
            )
            logger.error(f"[FAILED] Sale {sale_id} marked as FAILED: {error_message}")
        except Exception as e:
            logger.warning(f"Failed to mark sale {sale_id} as failed: {e}")

    def get_sync_status(self, sale_id: str) -> Optional[dict]:
        """
        Get sync status for a sale

        Args:
            sale_id: Lightspeed sale ID

        Returns:
            Dict with sync status or None if not found
        """
        try:
            return self.db.get_item(
                job_type=self.job_type,
                source=self.source,
                external_id=sale_id
            )
        except Exception as e:
            logger.warning(f"Failed to get sync status for {sale_id}: {e}")
            return None

    def is_already_synced(self, sale_id: str) -> bool:
        """
        Check if a sale has already been successfully synced

        Args:
            sale_id: Lightspeed sale ID

        Returns:
            True if already synced, False otherwise
        """
        status = self.get_sync_status(sale_id)
        if status and status.get('status') == SyncStatus.SUCCESS.value:
            logger.info(f"Sale {sale_id} already synced (MYOB Ref: {status.get('target_ref')})")
            return True
        return False

    def get_failed_sales(self, max_retries: int = 3) -> list:
        """
        Get list of sales that failed sync (for retry)

        Args:
            max_retries: Maximum retry count to include

        Returns:
            List of failed sale records
        """
        try:
            response = (
                self.db.supabase
                .table(self.db.table)
                .select("*")
                .eq("job_type", self.job_type)
                .eq("source", self.source)
                .eq("status", SyncStatus.FAIL.value)
                .lte("retry_count", max_retries)
                .execute()
            )
            return response.data if response.data else []
        except Exception as e:
            logger.error(f"Failed to get failed sales: {e}")
            return []

    def get_sync_summary(self) -> dict:
        """
        Get summary statistics of MYOB sync

        Returns:
            Dict with counts of pending/success/failed
        """
        try:
            # Get counts for each status
            pending = (
                self.db.supabase
                .table(self.db.table)
                .select("*", count="exact")
                .eq("job_type", self.job_type)
                .eq("source", self.source)
                .eq("status", SyncStatus.PENDING.value)
                .execute()
            )

            success = (
                self.db.supabase
                .table(self.db.table)
                .select("*", count="exact")
                .eq("job_type", self.job_type)
                .eq("source", self.source)
                .eq("status", SyncStatus.SUCCESS.value)
                .execute()
            )

            failed = (
                self.db.supabase
                .table(self.db.table)
                .select("*", count="exact")
                .eq("job_type", self.job_type)
                .eq("source", self.source)
                .eq("status", SyncStatus.FAIL.value)
                .execute()
            )

            return {
                "pending": pending.count if pending else 0,
                "success": success.count if success else 0,
                "failed": failed.count if failed else 0,
                "total": (pending.count or 0) + (success.count or 0) + (failed.count or 0)
            }
        except Exception as e:
            logger.error(f"Failed to get sync summary: {e}")
            return {"pending": 0, "success": 0, "failed": 0, "total": 0}
