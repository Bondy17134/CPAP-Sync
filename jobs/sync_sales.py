"""
FilterSales - Refactored with Domain Separation
Orchestrates the 5 domain modules to process sales syncs.
"""
# Import logging module
from utils.logging import LoggingSetup
from utils.constants import MASTER_CUSTOMER_LIST_ID, SUPABASE_API_KEY, SUPABASE_URL

from classes.api_client_lightspeed import LightspeedAPI
from classes.api_client_klaviyo import KlaviyoAPI
from classes.config.klaviyo_config import KlaviyoConfig
from classes.tracking_supabase import SupabaseTrackingDB

# Import domain modules
from jobs.domains.sales_retriever import SalesRetriever
from jobs.domains.sales_filter import SalesFilter
from jobs.domains.customer_manager import CustomerManager
from jobs.domains.event_builder import EventBuilder
from jobs.domains.list_manager import ListManager


class SyncSales:
    """
    Orchestrates sales filtering and Klaviyo sync using domain modules.

    This refactored version separates concerns into 5 reusable domains:
    1. SalesRetriever - Fetch sales from various sources
    2. SalesFilter - Filter sales by SKUs or config
    3. CustomerManager - Find/create customer profiles
    4. EventBuilder - Build Klaviyo events
    5. ListManager - Manage profile list memberships
    """

    def __init__(self, start_date=None, end_date=None, use_supabase_configs=True):
        """
        Initialize with domain modules and reference data.

        Args:
            start_date (str): Start date for sales fetch (YYYY-MM-DD). Default: 3 days ago
            end_date (str): End date for sales fetch (YYYY-MM-DD). Default: yesterday
            use_supabase_configs (bool): Load product configs from Supabase (default: True)
        """
        # Set default dates if not provided
        from datetime import datetime, timedelta
        if not start_date:
            start_date = (datetime.today() - timedelta(days=3)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = (datetime.today() - timedelta(days=1)).strftime('%Y-%m-%d')
        # Initialize tracking DB 
        self.tracking_db = SupabaseTrackingDB(SUPABASE_URL, SUPABASE_API_KEY)

        # Initialize domain modules
        self.sales_retriever = SalesRetriever()

        # Initialize sales filter with optional Supabase config
        if use_supabase_configs:
            self.sales_filter = SalesFilter(
                config_source='supabase',
                supabase_client=self.tracking_db.supabase
            )
        else:
            self.sales_filter = SalesFilter(config_source='hardcoded')

        self.customer_manager = CustomerManager()
        self.event_builder = EventBuilder()
        self.list_manager = ListManager()

        # Initialize API clients (still needed for some operations)
        self.lightspeed = LightspeedAPI(KlaviyoConfig())
        self.klaviyo = KlaviyoAPI(KlaviyoConfig())

        # Initialize logging
        self.master_customer_list_id = MASTER_CUSTOMER_LIST_ID

        # Fetch reference data
        self.registers = self.lightspeed.get_registers()

        # Fetch sales
        self.start_date = start_date
        self.end_date = end_date
        self.sales = self.sales_retriever.get_sales('lightspeed', start_date, end_date)

        # Set up logger 
        self.logger = LoggingSetup.setup_logger('SyncSales')

    def process_sync(self, sync_type):
        """
        Generic sync processor - works for ANY sync type defined in config.

        Args:
            sync_type (str): Type of sync ('cpap_machines', 'cpap_trials', etc.)

        Returns:
            list: Processed sales
        """
        self.logger.info(f"Starting {sync_type} sync process")

        # 1. Get filter config for this sync type
        config = self.sales_filter.get_filter_config(sync_type)

        # Define a job_type string for tracking DB
        job_type = f"lightspeed_{sync_type}_to_klaviyo"
        source = 'lightspeed'

        # 2. Filter sales by SKUs from config
        filtered_sales = self.sales_filter.filter_by_skus(self.sales, config['skus'])
        total_filtered = len(filtered_sales)

        self.logger.info(f"Total sales filtered for {config['category_name']}: {total_filtered}")

        # 3. Process each sale
        for index, sale in enumerate(filtered_sales):
            external_id = sale.get("receipt_number") or str(sale.get("id"))

            # Idempotency check: skip if already successfully processed
            existing = self.tracking_db.get_item(job_type, source, external_id)
            if existing and existing['status'] == 'SUCCESS':
                self.logger.info(f"Skipping {external_id} - already processed")
                continue

            try:
                # Create / ensure a PENDING row for this sale in tracking DB
                self.tracking_db.upsert_pending(
                    job_type=job_type,
                    source=source,
                    external_id=external_id,
                )

                self.logger.info(f"{"*" * 50}\n")
                self.logger.info(f"Processing {config['category_name']} Sale {sale['id']} - {sale['receipt_number']} {index + 1}/{total_filtered}")

                # Get outlet name
                outlet = next((register for register in self.registers if register['id'] == sale['register_id']), {"name": "Unknown Outlet"})
                outlet_name = outlet['name']

                # Get customer from Lightspeed
                customer = self.lightspeed.get_customer_by_id(sale['customer_id'])['data']
                self.logger.info(f"{customer['first_name']}, {customer['last_name']}, {customer['email']}, {sale['receipt_number']}, {sale['created_at']}")

                # Skip if no email (mark as SUCCESS to avoid reprocessing)
                if not customer.get('email'):
                    self.logger.warning(f"Skipping Sale {sale['id']} - {sale['receipt_number']} as customer email is missing")
                    self.tracking_db.mark_failure(
                        job_type, source, external_id, "Missing customer email"
                    )
                    self.tracking_db.mark_success(
                        job_type=job_type,
                        source=source,
                        external_id=external_id,
                        target_ref=None, # no Klaviyo profile 
                    )
                    continue

                # Find or create Klaviyo profile 
                profile = self.customer_manager.get_or_create_profile(customer, source='lightspeed')
                if not profile:
                    self.logger.warning(f"Failed to get/create profile for {customer.get('email')}")
                    self.tracking_db.mark_failure(
                        job_type, source, external_id, "Failed to get/create Klaviyo profile"
                        )
                    # treat as failure so we can retry / investigate later
                    self.tracking_db.mark_failure(
                        job_type=job_type, 
                        source=source, 
                        external_id=external_id, 
                        error_message="Failed to get/create Klaviyo profile")
                    continue

                # Remove from DS Customer Master List if present
                self.list_manager.remove_from_ds_customer_list_if_present(profile)

                # Build event
                event_data = self.event_builder.build_sale_event(
                    sale=sale,
                    profile_id=profile['id'],
                    event_name=config['event_name'],
                    sku_list=config['skus'],
                    outlet_name=outlet_name
                )

                # Create event in Klaviyo
                self.klaviyo.create_event(event_data)

                # Add to master list
                self.list_manager.add_to_list(
                    profile_id=profile['id'],
                    list_id=self.master_customer_list_id,
                    check_suppression=True,
                    profile=profile
                )

                # Mark as SUCCESS in tracking DB
                self.tracking_db.mark_success(
                    job_type=job_type,
                    source=source,
                    external_id=external_id,
                    target_ref=profile['id']
                )

            except Exception as e:
                self.logger.error(f"Error processing {config['category_name']} sale {sale['id']} - {sale['receipt_number']}: {e}")
                self.tracking_db.mark_failure(
                    job_type, source, external_id, str(e)
                )
                continue

        self.logger.info(f"{config['category_name']} Processing Completed")
        return filtered_sales

    # Convenience methods for specific sync types
    def filter_cpap_machines(self):
        """Process sales containing CPAP machine SKUs"""
        return self.process_sync('cpap_machines')

    def filter_cpap_trials(self):
        """Process sales containing CPAP trial SKUs"""
        return self.process_sync('cpap_trials')

    def filter_post_study_consults(self):
        """Process sales containing post-study consult SKUs"""
        return self.process_sync('post_study_consults')

    def filter_sleep_studies(self):
        """Process sales containing sleep study SKUs"""
        return self.process_sync('sleep_studies')

    # Legacy method for backward compatibility
    def filter_sales_by_skus(self, sku_list):
        """
        Legacy method - delegates to SalesFilter domain.
        Kept for backward compatibility.
        """
        return self.sales_filter.filter_by_skus(self.sales, sku_list)