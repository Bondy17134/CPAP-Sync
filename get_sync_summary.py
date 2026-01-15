"""
Get combined sync summary from Supabase for both Klaviyo and MYOB
"""
from classes.tracking_supabase import SupabaseTrackingDB
from utils.constants import SUPABASE_URL, SUPABASE_API_KEY

def get_combined_sync_summary():
    """Get summary of all sync operations"""
    db = SupabaseTrackingDB(SUPABASE_URL, SUPABASE_API_KEY)

    print("=" * 70)
    print("COMBINED SYNC SUMMARY - ALL WORKFLOWS")
    print("=" * 70)

    # Get all items
    try:
        response = db.supabase.table('sync_items').select('job_type, status').execute()

        if not response.data:
            print("No sync items found")
            return

        # Count by job_type and status
        summary = {}

        for item in response.data:
            job_type = item['job_type']
            status = item['status']

            if job_type not in summary:
                summary[job_type] = {'PENDING': 0, 'SUCCESS': 0, 'FAIL': 0, 'TOTAL': 0}

            summary[job_type][status] += 1
            summary[job_type]['TOTAL'] += 1

        # Display results
        for job_type, counts in sorted(summary.items()):
            print(f"\n{job_type}:")
            print(f"  Total: {counts['TOTAL']}")
            print(f"  Success: {counts['SUCCESS']}")
            print(f"  Pending: {counts['PENDING']}")
            print(f"  Failed: {counts['FAIL']}")

        # Grand totals
        grand_total = sum(s['TOTAL'] for s in summary.values())
        grand_success = sum(s['SUCCESS'] for s in summary.values())
        grand_pending = sum(s['PENDING'] for s in summary.values())
        grand_fail = sum(s['FAIL'] for s in summary.values())

        print("\n" + "=" * 70)
        print("GRAND TOTALS")
        print("=" * 70)
        print(f"Total Items: {grand_total}")
        print(f"Success: {grand_success} ({100*grand_success/grand_total if grand_total > 0 else 0:.1f}%)")
        print(f"Pending: {grand_pending}")
        print(f"Failed: {grand_fail} ({100*grand_fail/grand_total if grand_total > 0 else 0:.1f}%)")

    except Exception as e:
        print(f"Error: {e}")

def get_failed_items(limit=10):
    """Get recent failed items for review"""
    db = SupabaseTrackingDB(SUPABASE_URL, SUPABASE_API_KEY)

    print("\n" + "=" * 70)
    print(f"RECENT FAILED ITEMS (Last {limit})")
    print("=" * 70)

    try:
        response = (
            db.supabase
            .table('sync_items')
            .select('*')
            .eq('status', 'FAIL')
            .order('updated_at', desc=True)
            .limit(limit)
            .execute()
        )

        if not response.data:
            print("No failed items found")
            return

        for item in response.data:
            print(f"\nJob: {item['job_type']}")
            print(f"  External ID: {item['external_id']}")
            print(f"  Error: {item['error_message']}")
            print(f"  Retry Count: {item['retry_count']}")
            print(f"  Updated: {item['updated_at']}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Get sync summary from Supabase')
    parser.add_argument('--failed', action='store_true', help='Show recent failed items')
    parser.add_argument('--limit', type=int, default=10, help='Limit for failed items')

    args = parser.parse_args()

    get_combined_sync_summary()

    if args.failed:
        get_failed_items(limit=args.limit)
