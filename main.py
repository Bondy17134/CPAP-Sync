"""
Main entry point for CPAP-Sync
Supports both Klaviyo and MYOB sync workflows
"""
import sys
import argparse
import logging

# Klaviyo sync imports
from jobs.sync_sales import SyncSales

# MYOB sync imports
from jobs.sync_myob import run_myob_sync
from classes.config.myob_config import MYOBConfig
from classes.api_client_myob import MYOBAPI
from classes.api_client_lightspeed import LightspeedAPI
from jobs.domains.sales_retriever import SalesRetriever
from classes.tracking_myob import MYOBSyncTracker
from utils.logging import setup_logging, log_section_start, log_section_end
from utils.constants import SUPABASE_URL, SUPABASE_API_KEY


def run_myob_workflow(date_from=None, date_to=None):
    """
    Run complete MYOB invoice sync workflow

    Args:
        date_from: Start date (YYYY-MM-DD) - defaults to 3 days ago
        date_to: End date (YYYY-MM-DD) - defaults to yesterday
    """
    setup_logging()
    logger = logging.getLogger(__name__)

    try:
        logger.info("Starting MYOB invoice sync workflow...")
        results = run_myob_sync(date_from=date_from, date_to=date_to)

        # Show summary
        logger.info("\n" + "=" * 70)
        logger.info("SYNC SUMMARY")
        logger.info("=" * 70)
        logger.info(f"[SUCCESS] Synced: {results['success_count']} invoices")
        logger.info(f"[SKIPPED] Already synced: {results['skip_count']} invoices")
        logger.info(f"[FAILED] Errors: {results['error_count']} invoices")
        logger.info("=" * 70)

        # Exit with appropriate code
        if results['error_count'] > 0:
            logger.warning("Some invoices failed to sync. Check logs for details.")
            sys.exit(1)
        else:
            logger.info("All invoices synced successfully!")
            sys.exit(0)

    except Exception as e:
        logger.error(f"Fatal error during MYOB sync: {e}")
        import traceback
        logger.error(traceback.format_exc())
        sys.exit(1)


def run_dashboard():
    """Display sync dashboard with statistics"""
    import subprocess
    subprocess.run([sys.executable, "dashboard_sync.py"])

def run_klaviyo_sync(date_from=None, date_to=None):
    """
    Run Klaviyo sync workflow

    Args:
        date_from: Start date (YYYY-MM-DD) - defaults to 3 days ago
        date_to: End date (YYYY-MM-DD) - defaults to yesterday
    """
    setup_logging()
    logger = logging.getLogger(__name__)

    logger.info("=" * 70)
    logger.info("STARTING KLAVIYO SYNC WORKFLOW")
    logger.info("=" * 70)

    # Initialize sync with date range
    filter_sales_instance = SyncSales(start_date=date_from, end_date=date_to)

    logger.info(f"Date range: {filter_sales_instance.start_date} to {filter_sales_instance.end_date}")
    logger.info(f"Total sales fetched: {len(filter_sales_instance.sales)}")

    logger.info("\n" + "="*70)
    logger.info("RUNNING INDIVIDUAL SYNC JOBS")
    logger.info("="*70)

    # Run each filtering job individually
    # Uncomment the jobs you want to run:

    logger.info("\n[1] CPAP Machines Sync")
    # results = filter_sales_instance.filter_cpap_machines()
    # logger.info(f"Result: {results}")

    logger.info("\n[2] CPAP Trials Sync")
    # results = filter_sales_instance.filter_cpap_trials()
    # logger.info(f"Result: {results}")

    logger.info("\n[3] Post-Study Consults Sync")
    # results = filter_sales_instance.filter_post_study_consults()
    # logger.info(f"Result: {results}")

    logger.info("\n[4] Sleep Studies Sync")
    # results = filter_sales_instance.filter_sleep_studies()
    # logger.info(f"Result: {results}")

    logger.info("\n" + "="*70)
    logger.info("KLAVIYO SYNC COMPLETED")
    logger.info("="*70)
    logger.info("Note: Uncomment specific sync jobs in main.py to execute them")


def main():
    """Main entry point with argument parsing"""
    parser = argparse.ArgumentParser(
        description='CPAP-Sync - Lightspeed to Klaviyo/MYOB sync',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # View sync dashboard (statistics and health)
  python main.py --dashboard

  # MYOB sync with default dates (last 3 days)
  python main.py --myob

  # MYOB sync with specific date range
  python main.py --myob --date_from 2025-12-01 --date_to 2025-12-05

  # Klaviyo sync with default dates (last 3 days)
  python main.py --klaviyo

  # Klaviyo sync with specific date range
  python main.py --klaviyo --date_from 2025-11-01 --date_to 2025-11-30
        """
    )

    parser.add_argument(
        '--dashboard',
        action='store_true',
        help='View sync dashboard with statistics and health status'
    )

    parser.add_argument(
        '--myob',
        action='store_true',
        help='Run MYOB sync workflow'
    )

    parser.add_argument(
        '--klaviyo',
        action='store_true',
        help='Run Klaviyo sync workflow'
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

    args = parser.parse_args()

    # Handle dashboard request
    if args.dashboard:
        run_dashboard()
        return

    # If no specific workflow specified, default to MYOB
    if not args.myob and not args.klaviyo:
        args.myob = True

    if args.myob:
        run_myob_workflow(
            date_from=args.date_from,
            date_to=args.date_to
        )
    elif args.klaviyo:
        run_klaviyo_sync(
            date_from=args.date_from,
            date_to=args.date_to
        )


if __name__ == "__main__":
    main()