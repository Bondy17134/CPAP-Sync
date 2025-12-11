"""
Main entry point for CPAP-Sync
Supports both Klaviyo and MYOB sync workflows
"""
import sys
import argparse
import logging

# Klaviyo sync imports
from jobs.get_lightspeed_sales_to_klaviyo import GetLightspeedSales
from jobs.sync_sales import SyncSales
from jobs.sync_homebase import SyncHomebase

# MYOB sync imports
from classes.config.myob_config import MYOBConfig
from classes.api_client_myob import MYOBAPI
from classes.api_client_lightspeed import LightspeedAPI
from jobs.domains.sales_retriever import SalesRetriever
from classes.tracking_myob import MYOBSyncTracker
from utils.logging import setup_logging, log_section_start, log_section_end
from utils.constants import SUPABASE_URL, SUPABASE_API_KEY


def test_myob_sync(date_from=None, date_to=None, limit=5):
    """
    Test MYOB sync with real Lightspeed data

    Args:
        date_from: Start date (YYYY-MM-DD) - defaults to 3 days ago
        date_to: End date (YYYY-MM-DD) - defaults to yesterday
        limit: Number of sales to process (for testing)
    """
    setup_logging()
    logger = logging.getLogger(__name__)

    log_section_start(logger, "MYOB SYNC TEST - REAL DATA")

    try:
        # 1. Setup configuration
        logger.info("Step 1: Loading configuration...")
        config = MYOBConfig()

        if not date_from:
            date_from = config.get_default_date_from()
        if not date_to:
            date_to = config.get_default_date_to()

        logger.info(f"Date range: {date_from} to {date_to}")
        logger.info(f"Processing limit: {limit} sales")

        # 2. Initialize API clients and tracking
        logger.info("\nStep 2: Initializing API clients and Supabase tracking...")
        myob_api = MYOBAPI(config)
        tracker = MYOBSyncTracker(SUPABASE_URL, SUPABASE_API_KEY)
        logger.info("[OK] MYOB API client initialized")
        logger.info("[OK] Supabase tracker initialized")

        # 3. Login to MYOB
        logger.info("\nStep 3: Logging into MYOB...")
        myob_api.login()
        logger.info("[OK] Successfully logged into MYOB")

        # 4. Fetch sales from Lightspeed
        logger.info(f"\nStep 4: Fetching sales from Lightspeed ({date_from} to {date_to})...")
        sales_retriever = SalesRetriever()
        sales = sales_retriever.get_sales_from_lightspeed(date_from, date_to)
        logger.info(f"[OK] Fetched {len(sales)} sales from Lightspeed")

        if not sales:
            logger.warning("No sales found for the specified date range")
            myob_api.logout()
            return

        # 5. Process first N sales (for testing)
        test_sales = sales[:limit]
        logger.info(f"\nStep 5: Processing {len(test_sales)} sales (test limit)...")

        success_count = 0
        skip_count = 0
        error_count = 0

        for i, sale in enumerate(test_sales, 1):
            sale_id = sale.get('id')
            logger.info(f"\n--- Sale {i}/{len(test_sales)} ---")
            logger.info(f"  Sale ID: {sale_id}")
            logger.info(f"  Receipt: {sale.get('receipt_number')}")
            logger.info(f"  Date: {sale.get('sale_date')}")
            logger.info(f"  Total: ${sale.get('total_price', 0):.2f}")
            logger.info(f"  Customer ID: {sale.get('customer_id')}")
            logger.info(f"  Line Items: {len(sale.get('line_items', []))}")

            # Check if already synced (idempotency)
            if tracker.is_already_synced(sale_id):
                logger.info(f"  [SKIP] Sale already synced to MYOB")
                skip_count += 1
                continue

            # Mark as pending in Supabase
            tracker.mark_invoice_pending(sale_id)

            # TODO: Add actual MYOB posting logic here
            # Example:
            # try:
            #     myob_ref = post_invoice_to_myob(sale, myob_api)
            #     tracker.mark_invoice_success(sale_id, myob_ref)
            #     success_count += 1
            # except Exception as e:
            #     tracker.mark_invoice_failed(sale_id, str(e))
            #     error_count += 1

            # For now, just simulate success
            logger.info(f"  [PENDING] Marked for MYOB sync in Supabase")
            success_count += 1

        # 6. Show summary from Supabase
        logger.info("\nStep 6: Fetching sync summary from Supabase...")
        summary = tracker.get_sync_summary()
        logger.info(f"  Total tracked: {summary['total']}")
        logger.info(f"  Success: {summary['success']}")
        logger.info(f"  Pending: {summary['pending']}")
        logger.info(f"  Failed: {summary['failed']}")

        # 7. Logout from MYOB
        logger.info("\nStep 7: Logging out from MYOB...")
        myob_api.logout()
        logger.info("[OK] Successfully logged out")

        log_section_end(logger,
            f"TEST COMPLETED\n"
            f"  Processed: {len(test_sales)} sales\n"
            f"  Success: {success_count}\n"
            f"  Skipped: {skip_count}\n"
            f"  Errors: {error_count}"
        )

    except Exception as e:
        logger.error(f"\n✗ Error during MYOB sync test: {e}")
        import traceback
        logger.error(traceback.format_exc())
        sys.exit(1)


def run_klaviyo_sync():
    """Run original Klaviyo sync workflow"""
    lightspeed_sales_fetcher = GetLightspeedSales()
    filter_sales_instance = SyncSales()
    homebase_job = SyncHomebase()

    # Test get sales from : Lightspeed
    fetch_sales_from_lightspeed = lightspeed_sales_fetcher.fetch_sales("2025-08-20", "2025-08-21")
    print(f"Fetched Sales from Lightspeed in main(): {fetch_sales_from_lightspeed}")

    print("\n" + "="*60)
    print("RUNNING INDIVIDUAL JOBS")
    print("="*60)

    # Run each filtering job individually
    # You can comment out any jobs you don't want to run

    #print(filter_sales_instance.filter_cpap_machines())
    #print(filter_sales_instance.filter_cpap_trials())
    #print(filter_sales_instance.filter_post_study_consults())
    #print(filter_sales_instance.filter_sleep_studies())
    #print(homebase_job.process_homebase_sync("2025-01-01", "2025-01-03"))


def main():
    """Main entry point with argument parsing"""
    parser = argparse.ArgumentParser(
        description='CPAP-Sync - Lightspeed to Klaviyo/MYOB sync',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Test MYOB sync with default dates (last 3 days)
  python main.py --myob

  # Test MYOB sync with specific date range
  python main.py --myob --date_from 2025-12-01 --date_to 2025-12-05

  # Test with limited number of sales
  python main.py --myob --limit 10

  # Run original Klaviyo sync
  python main.py --klaviyo
        """
    )

    parser.add_argument(
        '--myob',
        action='store_true',
        help='Run MYOB sync test'
    )

    parser.add_argument(
        '--klaviyo',
        action='store_true',
        help='Run Klaviyo sync (original workflow)'
    )

    parser.add_argument(
        '--date_from',
        type=str,
        help='Start date in YYYY-MM-DD format (default: 3 days ago)'
    )

    parser.add_argument(
        '--date_to',
        type=str,
        help='End date in YYYY-MM-DD format (default: yesterday)'
    )

    parser.add_argument(
        '--limit',
        type=int,
        default=5,
        help='Number of sales to process for testing (default: 5)'
    )

    args = parser.parse_args()

    # If no specific workflow specified, default to MYOB
    if not args.myob and not args.klaviyo:
        args.myob = True

    if args.myob:
        test_myob_sync(
            date_from=args.date_from,
            date_to=args.date_to,
            limit=args.limit
        )
    elif args.klaviyo:
        run_klaviyo_sync()


if __name__ == "__main__":
    main()