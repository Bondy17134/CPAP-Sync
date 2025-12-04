from jobs.sync_homebase import SyncHomebase

def test_homebase_job():
    homebase_job = SyncHomebase()

    print("\n" + "="*60)
    print("TESTING HOMEBASE JOB")
    print("="*60)

    # Test: Process Homebase Sync
    print("\n[1/1] Testing process_homebase_sync()...")

    # Use a recent date range for testing
    date_from = "2025-01-01"
    date_to = "2025-01-31"

    try:
        homebase_job.process_homebase_sync(date_from, date_to)
        print(f"[OK] Homebase sync completed successfully")
    except Exception as e:
        print(f"[ERROR] Homebase sync failed: {e}")
        raise

    print("\n" + "="*60)
    print("HOMEBASE JOB TEST COMPLETED!")
    print("="*60)

if __name__ == "__main__":
    test_homebase_job()
