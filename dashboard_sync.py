"""
Interactive Sync Dashboard
View real-time sync statistics for Klaviyo and MYOB workflows
"""
from classes.tracking_supabase import SupabaseTrackingDB
from utils.constants import SUPABASE_URL, SUPABASE_API_KEY
from datetime import datetime, timedelta

def print_header(title):
    """Print formatted header"""
    print("\n" + "=" * 70)
    print(f" {title}")
    print("=" * 70)

def get_sync_stats_by_date(days_back=7):
    """Get sync statistics for the last N days"""
    db = SupabaseTrackingDB(SUPABASE_URL, SUPABASE_API_KEY)

    print_header("SYNC ACTIVITY - LAST 7 DAYS")

    try:
        cutoff_date = (datetime.now() - timedelta(days=days_back)).isoformat()

        response = (
            db.supabase
            .table('sync_items')
            .select('job_type, status, created_at')
            .gte('created_at', cutoff_date)
            .execute()
        )

        if not response.data:
            print("No sync activity in the last 7 days")
            return

        # Group by date
        by_date = {}

        for item in response.data:
            date = item['created_at'][:10]  # Get YYYY-MM-DD
            job_type = item['job_type']
            status = item['status']

            if date not in by_date:
                by_date[date] = {}

            if job_type not in by_date[date]:
                by_date[date][job_type] = {'SUCCESS': 0, 'PENDING': 0, 'FAIL': 0}

            by_date[date][job_type][status] += 1

        # Display by date
        for date in sorted(by_date.keys(), reverse=True):
            print(f"\n{date}:")
            for job_type, counts in by_date[date].items():
                total = counts['SUCCESS'] + counts['PENDING'] + counts['FAIL']
                print(f"  {job_type:45} | Total: {total:3} | Success: {counts['SUCCESS']:3} | Fail: {counts['FAIL']:2}")

    except Exception as e:
        print(f"Error: {e}")

def get_workflow_health():
    """Get health status of each workflow"""
    db = SupabaseTrackingDB(SUPABASE_URL, SUPABASE_API_KEY)

    print_header("WORKFLOW HEALTH STATUS")

    try:
        response = db.supabase.table('sync_items').select('job_type, status, retry_count').execute()

        if not response.data:
            print("No sync items found")
            return

        # Analyze each workflow
        workflows = {}

        for item in response.data:
            job_type = item['job_type']
            status = item['status']
            retry_count = item.get('retry_count', 0)

            if job_type not in workflows:
                workflows[job_type] = {
                    'total': 0,
                    'success': 0,
                    'pending': 0,
                    'fail': 0,
                    'high_retries': 0
                }

            workflows[job_type]['total'] += 1
            workflows[job_type][status.lower()] += 1

            if retry_count > 2:
                workflows[job_type]['high_retries'] += 1

        # Display health
        for job_type, stats in sorted(workflows.items()):
            success_rate = (stats['success'] / stats['total'] * 100) if stats['total'] > 0 else 0

            # Health indicator
            if success_rate >= 95 and stats['fail'] == 0:
                health = "[HEALTHY]"
            elif success_rate >= 90:
                health = "[WARNING]"
            else:
                health = "[CRITICAL]"

            print(f"\n{health} {job_type}")
            print(f"  Total Items: {stats['total']}")
            print(f"  Success Rate: {success_rate:.1f}%")
            print(f"  Pending: {stats['pending']}")
            print(f"  Failed: {stats['fail']}")

            if stats['high_retries'] > 0:
                print(f"  High Retries (>2): {stats['high_retries']} items")

    except Exception as e:
        print(f"Error: {e}")

def get_top_errors(limit=5):
    """Get most common error messages"""
    db = SupabaseTrackingDB(SUPABASE_URL, SUPABASE_API_KEY)

    print_header(f"TOP {limit} ERROR MESSAGES")

    try:
        response = (
            db.supabase
            .table('sync_items')
            .select('error_message, job_type')
            .eq('status', 'FAIL')
            .not_.is_('error_message', 'null')
            .execute()
        )

        if not response.data:
            print("No errors found - all workflows healthy!")
            return

        # Count error messages
        error_counts = {}

        for item in response.data:
            error_msg = item['error_message']
            job_type = item['job_type']

            key = f"{error_msg} ({job_type})"

            if key in error_counts:
                error_counts[key] += 1
            else:
                error_counts[key] = 1

        # Sort and display top errors
        sorted_errors = sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:limit]

        for i, (error_key, count) in enumerate(sorted_errors, 1):
            print(f"\n{i}. {error_key}")
            print(f"   Occurrences: {count}")

    except Exception as e:
        print(f"Error: {e}")

def main():
    """Main dashboard function"""
    print("\n" + "=" * 70)
    print(" CPAP-SYNC DASHBOARD")
    print(" Real-time sync monitoring for Klaviyo and MYOB workflows")
    print("=" * 70)
    print(f" Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Overall summary
    db = SupabaseTrackingDB(SUPABASE_URL, SUPABASE_API_KEY)

    try:
        response = db.supabase.table('sync_items').select('status').execute()

        if response.data:
            total = len(response.data)
            success = sum(1 for item in response.data if item['status'] == 'SUCCESS')
            pending = sum(1 for item in response.data if item['status'] == 'PENDING')
            fail = sum(1 for item in response.data if item['status'] == 'FAIL')

            print_header("OVERALL STATISTICS")
            print(f"Total Sync Items: {total}")
            print(f"Success: {success} ({100*success/total:.1f}%)")
            print(f"Pending: {pending} ({100*pending/total:.1f}%)")
            print(f"Failed: {fail} ({100*fail/total:.1f}%)")

    except Exception as e:
        print(f"Error: {e}")

    # Detailed sections
    get_workflow_health()
    get_sync_stats_by_date(days_back=7)
    get_top_errors(limit=5)

    print("\n" + "=" * 70)
    print(" END OF DASHBOARD")
    print("=" * 70 + "\n")

if __name__ == '__main__':
    main()
