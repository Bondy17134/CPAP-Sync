from jobs.domains.homebase_retriever import HomebaseRetriever
from jobs.domains.customer_manager import CustomerManager
from jobs.domains.event_builder import EventBuilder
from jobs.domains.list_manager import ListManager

from classes.api_client_homebase import HomebaseAPI
from classes.api_client_klaviyo import KlaviyoAPI
from classes.config import Config

# Import logging module
from utils.logger import LoggingSetup

class SyncHomebase:
    def __init__(self):
        self.homebase = HomebaseRetriever(Config())
        self.customer_manager = CustomerManager()
        self.event_builder = EventBuilder()
        self.lists_manager = ListManager()

        self.homebase_api = HomebaseAPI(Config())
        self.klaviyo = KlaviyoAPI(Config())
        
        # Set up logger 
        self.logger = LoggingSetup.setup_logger('SyncHomebase')

    def process_homebase_sync(self, date_from, date_to):
        self.logger.info(f"Starting Homebase Patient Sync")

        patients = self.homebase.get_patients(date_from, date_to)
        self.logger.info(f"Fetched {len(patients)} patients from Homebase")

        for patient in patients:
            try:
                self.logger.info(f"Processing patient {patient.get('email')} from Homebase")

                if not patient["email"]:
                    self.logger.info("Patient has no email, skipping")
                    continue

                # Get or create Klaviyo profile
                profile = self.customer_manager.get_or_create_profile(patient, source='homebase')

                if not profile:
                    self.logger.info("Failed to get or create Homebase profile, skipping")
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

                # Add to list (same pattern as sync_sales.py)
                self.lists_manager.add_to_list(
                    profile_id=profile['id'],
                    list_id=self.list_id,
                    check_suppression=True,
                    profile=profile
                )

            except Exception as e:
                self.logger.error(f"Error processing patient {patient.get('email')}: {e}")
                continue

        self.logger.info(f"Homebase Patient Sync Completed")




