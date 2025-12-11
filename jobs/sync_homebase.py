# Import logging module
from utils.logging import LoggingSetup
from utils.constants import LEADS_LIST_ID, SUPABASE_API_KEY, SUPABASE_URL

# Import domain modules
from jobs.domains.homebase_retriever import HomebaseRetriever
from jobs.domains.customer_manager import CustomerManager
from jobs.domains.event_builder import EventBuilder
from jobs.domains.list_manager import ListManager

# Import API clients and tracking
from classes.api_client_homebase import HomebaseAPI
from classes.api_client_klaviyo import KlaviyoAPI
from classes.config.klaviyo_config import KlaviyoConfig
from classes.tracking_supabase import SupabaseTrackingDB

class SyncHomebase:
    def __init__(self):

        # Initialize domain modules
        self.homebase = HomebaseRetriever(KlaviyoConfig())
        self.customer_manager = CustomerManager()
        self.event_builder = EventBuilder()
        self.lists_manager = ListManager()

        self.homebase_api = HomebaseAPI(KlaviyoConfig())
        self.klaviyo = KlaviyoAPI(KlaviyoConfig())

        # Initialize tracking DB
        self.tracking_db = SupabaseTrackingDB(SUPABASE_URL, SUPABASE_API_KEY)

        # Initialize list ID
        self.list_id = LEADS_LIST_ID

        # Set up logger
        self.logger = LoggingSetup.setup_logger('SyncHomebase')

    def process_homebase_sync(self, date_from, date_to):
        self.logger.info(f"Starting Homebase Patient Sync")

        # Define job type and source for tracking
        job_type = "homebase_patients_to_klaviyo"
        source = "homebase"

        patients = self.homebase.get_patients(date_from, date_to)
        self.logger.info(f"Fetched {len(patients)} patients from Homebase")

        for patient in patients:
            # Use patient email or ID as external_id
            external_id = patient.get("email") or patient.get("id", "unknown")

            # Idempotency check: skip if already successfully processed
            existing = self.tracking_db.get_item(job_type, source, external_id)
            if existing and existing['status'] == 'SUCCESS':
                self.logger.info(f"Skipping patient {external_id} - already processed")
                continue

            try:
                # Track as pending in Supabase
                self.tracking_db.upsert_pending(
                    job_type=job_type,
                    source=source,
                    external_id=external_id
                )

                self.logger.info(f"Processing patient {patient.get('email')} from Homebase")

                if not patient.get("email"):
                    self.logger.warning("Patient has no email, skipping")
                    self.tracking_db.mark_failure(
                        job_type=job_type,
                        source=source,
                        external_id=external_id,
                        error_message="Missing patient email"
                    )
                    continue

                # Get or create Klaviyo profile
                profile = self.customer_manager.get_or_create_profile(patient, source='homebase')

                if not profile:
                    self.logger.warning("Failed to get or create Homebase profile, skipping")
                    self.tracking_db.mark_failure(
                        job_type=job_type,
                        source=source,
                        external_id=external_id,
                        error_message="Failed to get/create Klaviyo profile"
                    )
                    continue

                # Build event
                event_data = self.event_builder.build_patient_event(
                    patient=patient,
                    profile_id=profile['id'],
                    event_name='Patient Registered',
                    source='Homebase'
                )

                # Create event in Klaviyo
                self.klaviyo.create_event(event_data)

                # Add to list
                self.lists_manager.add_to_list(
                    profile_id=profile['id'],
                    list_id=self.list_id,
                    check_suppression=True,
                    profile=profile
                )

                # Mark as success in tracking DB
                self.tracking_db.mark_success(
                    job_type=job_type,
                    source=source,
                    external_id=external_id,
                    target_ref=profile['id']
                )

            except Exception as e:
                self.logger.error(f"Error processing patient {patient.get('email')}: {e}")
                self.tracking_db.mark_failure(
                    job_type=job_type,
                    source=source,
                    external_id=external_id,
                    error_message=str(e)
                )
                continue

        self.logger.info(f"Homebase Patient Sync Completed")




