"""
MYOB Invoice Sync Orchestrator
Syncs Lightspeed sales to MYOB accounting system with idempotency tracking
"""

import logging
from datetime import datetime, timedelta
from utils.logging import LoggingSetup
from utils.constants import SUPABASE_API_KEY, SUPABASE_URL

from classes.api_client_lightspeed import LightspeedAPI
from classes.api_client_myob import MYOBAPI
from classes.config.myob_config import MYOBConfig
from classes.tracking_myob import MYOBSyncTracker

# Import domain modules
from jobs.domains.invoice_poster import InvoicePoster


class SyncMyob:
    """
    Orchestrates Lightspeed → MYOB invoice sync using domain-driven architecture.

    Workflow:
    1. Fetch sales from Lightspeed (within date range)
    2. Fetch supporting data (products, customers, registers, customer groups)
    3. For each sale:
       - Check if already synced (Supabase tracking)
       - Post invoice to MYOB (InvoicePoster domain)
       - Post payments
       - Track status
    4. Generate summary report
    """

    def __init__(self, date_from=None, date_to=None):
        """
        Initialize MYOB sync orchestrator

        Args:
            date_from (str): Start date YYYY-MM-DD (default: 3 days ago)
            date_to (str): End date YYYY-MM-DD (default: yesterday)
        """
        # Initialize configuration
        self.config = MYOBConfig()

        # Set default date range if not provided
        if not date_from:
            date_from = (datetime.today() - timedelta(days=3)).strftime('%Y-%m-%d')
        if not date_to:
            date_to = (datetime.today() - timedelta(days=1)).strftime('%Y-%m-%d')

        self.date_from = date_from
        self.date_to = date_to

        # Initialize logger
        self.logger = LoggingSetup.setup_logger('SyncMyob')
        self.logger.info(f"Initializing MYOB sync for date range: {date_from} to {date_to}")

        # Initialize API clients
        self.lightspeed = LightspeedAPI(self.config)
        self.myob = MYOBAPI(self.config)

        # Initialize tracking
        self.tracker = MYOBSyncTracker(SUPABASE_URL, SUPABASE_API_KEY)

        # Initialize domain modules
        self.invoice_poster = InvoicePoster(
            myob_api=self.myob,
            lightspeed_api=self.lightspeed,
            supabase_tracker=self.tracker
        )

        # Fetch reference data (products, registers, customer groups)
        self.logger.info("Fetching reference data from Lightspeed...")
        self.products = self._fetch_products()
        self.registers = self._fetch_registers()
        self.customer_groups = self._fetch_customer_groups()
        self.logger.info(f"Loaded {len(self.products)} products, {len(self.registers)} registers, {len(self.customer_groups)} customer groups")

        # Sales will be fetched when run() is called
        self.sales = []
        self.customers = {}

    def _fetch_products(self):
        """Fetch all products from Lightspeed"""
        try:
            products = self.lightspeed.get_products()
            return products
        except Exception as e:
            self.logger.error(f"Error fetching products: {e}")
            return {}

    def _fetch_registers(self):
        """Fetch all registers from Lightspeed"""
        try:
            registers = self.lightspeed.get_registers()
            return registers
        except Exception as e:
            self.logger.error(f"Error fetching registers: {e}")
            return {}

    def _fetch_customer_groups(self):
        """Fetch customer groups from Lightspeed"""
        try:
            groups = self.lightspeed.get_customer_groups()
            return groups
        except Exception as e:
            self.logger.error(f"Error fetching customer groups: {e}")
            return []

    def _fetch_sales(self):
        """
        Fetch sales from Lightspeed for the configured date range

        Returns:
            list: Filtered sales (excludes Shopify sales and zero-value patient notes)
        """
        self.logger.info(f"Fetching sales from {self.date_from} to {self.date_to}...")

        try:
            # Get all sales (closed, on-account, on-account closed)
            sales = self.lightspeed.get_sales(self.date_from, self.date_to)
            self.logger.info(f"Fetched {len(sales)} total sales")

            # Filter out patient notes with no value
            sales = [
                sale for sale in sales
                if len(sale['line_items']) > 0 and (
                    self.products[sale['line_items'][0]['product_id']]['sku'] != "PATIENTNOTES"
                    or sale['total_price'] > 0
                )
            ]
            self.logger.info(f"After filtering patient notes: {len(sales)} sales")

            # Filter out Shopify sales (handled separately)
            sales = [sale for sale in sales if sale['source'] != 'SHOPIFY']
            self.logger.info(f"After filtering Shopify sales: {len(sales)} sales")

            return sales

        except Exception as e:
            self.logger.error(f"Error fetching sales: {e}")
            return []

    def _fetch_customers(self, sales):
        """
        Fetch customer data for all sales

        Args:
            sales (list): List of Lightspeed sales

        Returns:
            dict: Customers indexed by customer_id
        """
        self.logger.info("Fetching customer data...")

        try:
            customers = self.lightspeed.get_customers_from_sales(sales)
            self.logger.info(f"Fetched {len(customers)} unique customers")
            return customers
        except Exception as e:
            self.logger.error(f"Error fetching customers: {e}")
            return {}

    def run(self):
        """
        Execute the complete MYOB sync workflow

        Returns:
            dict: Summary with success/error/skip counts and details
        """
        self.logger.info("=" * 70)
        self.logger.info("STARTING MYOB INVOICE SYNC")
        self.logger.info("=" * 70)

        # Step 1: Fetch sales
        self.sales = self._fetch_sales()

        if not self.sales:
            self.logger.warning("No sales to process")
            return {
                'success_count': 0,
                'error_count': 0,
                'skip_count': 0,
                'details': []
            }

        # Step 2: Fetch customers
        self.customers = self._fetch_customers(self.sales)

        # Step 3: Login to MYOB
        self.logger.info("Logging into MYOB...")
        try:
            self.myob.login()
        except Exception as e:
            self.logger.error(f"Failed to login to MYOB: {e}")
            return {
                'success_count': 0,
                'error_count': len(self.sales),
                'skip_count': 0,
                'error': 'MYOB login failed'
            }

        try:
            # Step 4: Post invoices using InvoicePoster domain
            self.logger.info(f"Processing {len(self.sales)} sales...")
            results = self.invoice_poster.post_invoices_batch(
                sales=self.sales,
                customers=self.customers,
                products=self.products,
                registers=self.registers,
                customer_groups=self.customer_groups
            )

            # Step 5: Log summary
            self.logger.info("=" * 70)
            self.logger.info("MYOB INVOICE SYNC COMPLETED")
            self.logger.info("=" * 70)
            self.logger.info(f"[SUCCESS] Synced: {results['success_count']}")
            self.logger.info(f"[SKIPPED] Already synced: {results['skip_count']}")
            self.logger.info(f"[FAILED] Errors: {results['error_count']}")
            self.logger.info("=" * 70)

            # Print error details if any
            if results['error_count'] > 0:
                self.logger.info("\nError Details:")
                for error in results['errors'][:10]:  # Show first 10
                    self.logger.error(f"  Sale {error['sale_id']} ({error['receipt_number']}): {error['error']}")
                if len(results['errors']) > 10:
                    self.logger.info(f"  ... and {len(results['errors']) - 10} more errors")

            return results

        finally:
            # Always logout from MYOB
            try:
                self.myob.logout()
                self.logger.info("Logged out from MYOB")
            except Exception as e:
                self.logger.warning(f"Error during MYOB logout: {e}")


def run_myob_sync(date_from=None, date_to=None):
    """
    Convenience function to run MYOB sync

    Args:
        date_from (str): Start date YYYY-MM-DD (default: 3 days ago)
        date_to (str): End date YYYY-MM-DD (default: yesterday)

    Returns:
        dict: Sync results summary
    """
    sync = SyncMyob(date_from=date_from, date_to=date_to)
    return sync.run()


if __name__ == '__main__':
    # For standalone testing
    import argparse

    parser = argparse.ArgumentParser(description='Sync Lightspeed sales to MYOB')
    parser.add_argument('--date_from', type=str, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--date_to', type=str, help='End date (YYYY-MM-DD)')

    args = parser.parse_args()

    results = run_myob_sync(date_from=args.date_from, date_to=args.date_to)

    # Exit with appropriate code
    exit_code = 0 if results['error_count'] == 0 else 1
    exit(exit_code)
