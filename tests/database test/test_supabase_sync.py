"""
Quick test script to verify Supabase sync is working
"""
from utils.constants import SUPABASE_URL, SUPABASE_API_KEY
from classes.tracking_supabase import SupabaseTrackingDB, SyncStatus

def test_supabase_connection():
    print("=" * 60)
    print("Testing Supabase Connection & Sync")
    print("=" * 60)

    # Initialize Supabase client
    db = SupabaseTrackingDB(SUPABASE_URL, SUPABASE_API_KEY)

    # Test 1: Insert a pending item
    print("\n1. Testing upsert_pending...")
    try:
        db.upsert_pending(
            job_type="test_job",
            source="test_source",
            external_id="test_123"
        )
        print("[OK] Successfully inserted pending item")
    except Exception as e:
        print(f"[ERROR] Error inserting: {e}")
        return

    # Test 2: List all items
    print("\n2. Testing list_items...")
    try:
        items = db.list_items(limit=10)
        print(f"[OK] Found {len(items)} items in Supabase")
        if items:
            print("\nRecent items:")
            for item in items[:3]:
                print(f"  - {item['job_type']} | {item['external_id']} | {item['status']}")
    except Exception as e:
        print(f"[ERROR] Error listing: {e}")
        return

    # Test 3: Mark as success
    print("\n3. Testing mark_success...")
    try:
        db.mark_success(
            job_type="test_job",
            source="test_source",
            external_id="test_123",
            target_ref="profile_abc123"
        )
        print("[OK] Successfully marked as SUCCESS")
    except Exception as e:
        print(f"[ERROR] Error marking success: {e}")

    # Test 4: Get specific item
    print("\n4. Testing get_item...")
    try:
        item = db.get_item(
            job_type="test_job",
            source="test_source",
            external_id="test_123"
        )
        if item:
            print(f"[OK] Found item: status={item['status']}, target_ref={item.get('target_ref')}")
        else:
            print("[ERROR] Item not found")
    except Exception as e:
        print(f"[ERROR] Error getting item: {e}")

    # Test 5: Mark as failure
    print("\n5. Testing mark_failure...")
    try:
        db.upsert_pending(
            job_type="test_job_fail",
            source="test_source",
            external_id="test_456"
        )
        db.mark_failure(
            job_type="test_job_fail",
            source="test_source",
            external_id="test_456",
            error_message="Test error message",
            error_code="TEST_ERROR"
        )
        print("[OK] Successfully marked as FAIL")
    except Exception as e:
        print(f"[ERROR] Error marking failure: {e}")

    print("\n" + "=" * 60)
    print("Test Complete!")
    print("=" * 60)

if __name__ == "__main__":
    test_supabase_connection()
