"""
CustomerManager Domain
Responsible for finding or creating customer profiles in Klaviyo from various sources.
"""
import logging
from classes.api_client_klaviyo import KlaviyoAPI
from classes.api_client_lightspeed import LightspeedAPI
from classes.config.klaviyo_config import KlaviyoConfig as Config


class CustomerManager:
    """Manages customer profile operations across different data sources."""

    def __init__(self):
        """
        Initialize the CustomerManager with API clients and reference data.

        Sets up connections to Klaviyo and Lightspeed, and loads customer
        group data for enriching profiles.
        """
        self.klaviyo = KlaviyoAPI(Config())
        self.lightspeed = LightspeedAPI(Config())
        self.customer_groups = self.lightspeed.get_customer_groups()

    def get_or_create_profile(self, customer_data, source='lightspeed'):
        """
        Find existing profile or create new one - works with ANY data source.

        This is the main entry point for profile management. It handles the
        logic of searching for existing customers and creating new profiles
        when needed. Supports multiple source systems by delegating to
        source-specific creation methods.

        Args:
            customer_data (dict): Customer/patient data from any source system.
                                 Structure varies by source but must include 'email'.
            source (str): Data source identifier:
                         - 'lightspeed': Customer from Lightspeed POS
                         - 'homebase': Patient from Homebase/STA

        Returns:
            dict: Klaviyo profile object with id, attributes, relationships
                 Returns None if customer has no email (cannot create profile)

        Example:
            # From Lightspeed
            customer = lightspeed.get_customer_by_id("123")
            profile = manager.get_or_create_profile(customer, source='lightspeed')

            # From Homebase
            patient = homebase.get_patient_by_id("456")
            profile = manager.get_or_create_profile(patient, source='homebase')
        """
        email = customer_data.get('email')

        if not email:
            logging.warning("Customer has no email, cannot create Klaviyo profile")
            return None

        # Try to find existing profile
        profile = self.find_profile_by_email(email)

        if not profile:
            # Create new profile based on source
            if source == 'lightspeed':
                profile = self.create_profile_from_lightspeed(customer_data)
            elif source == 'homebase':
                profile = self.get_create_profile_from_homebase(customer_data)
            else:
                raise ValueError(f"Unsupported customer source: {source}")
        else:
            # Use first profile from results
            profile = profile[0]

        return profile

    def find_profile_by_email(self, email):
        """
        Search for existing Klaviyo profile by email.

        Args:
            email (str): Customer email

        Returns:
            list or None: List of matching profiles or None
        """
        logging.info(f"Looking up Klaviyo profile for {email}")
        return self.klaviyo.get_profile_by_email(email)

    def create_profile_from_lightspeed(self, customer):
        """
        Create Klaviyo profile using Lightspeed customer data.
        Extracted from filter_sales.py:123-140

        Args:
            customer (dict): Lightspeed customer data

        Returns:
            dict: Created Klaviyo profile
        """
        logging.info(f"Creating new Klaviyo profile for {customer['email']}")

        # Build address
        address = self.build_address(customer, 'lightspeed')

        # Get customer group name
        customer_group_name = next(
            (group['name'] for group in self.customer_groups
             if group['id'] == customer['customer_group_id']),
            "Unknown"
        )

        # Create profile
        profile = self.klaviyo.create_profile(
            customer['email'],
            customer['first_name'],
            customer['last_name'],
            customer['phone'],
            customer['mobile'],
            customer['customer_code'],
            address,
            customer['date_of_birth'],
            customer_group_name,
            customer['company_name'],
            "CPAP Direct"
        )

        # Refresh profile to include relationships (e.g. lists) after creation
        if profile:
            refreshed = self.klaviyo.get_profile_by_email(customer['email'])
            if refreshed:
                return refreshed[0]
        return profile

    def get_create_profile_from_homebase(self, employee):
        """
        Create or find Klaviyo profile from Homebase patient data.

        Converts patient/employee records from Homebase (Sleep Testing Australia)
        into Klaviyo marketing profiles. Checks for existing profile first to
        avoid duplicates.

        Args:
            employee (dict): Homebase patient data with structure:
                - email: Patient email address
                - name: Dict with 'first' and 'last' keys
                - phone_number: Primary phone
                - phone: Secondary phone
                - patient_id: Unique Homebase patient identifier
                - address: Dict with address, city, state, postal_code, country
                - date_of_birth: Patient DOB

        Returns:
            dict: Klaviyo profile object

        Note:
            Source is tagged as "Referral" in Klaviyo to distinguish
            from direct Lightspeed customers.
        """
        # Check if profile already exists to avoid duplicates
        profile = self.klaviyo.get_profile_by_email(employee['email'])

        if profile:
            return profile[0]

        # Build standardized address from Homebase format
        address = {
            "address1": employee["address"].get("address", ""),
            "city": employee["address"].get("city", ""),
            "region": employee["address"].get("state", ""),
            "zip": employee["address"].get("postal_code", ""),
            "country": employee["address"].get("country", "Australia"),
        }

        profile = self.klaviyo.create_profile(
            employee["email"],
            employee["name"]["first"],
            employee["name"]["last"],
            employee.get("phone_number", ""),
            employee.get("phone", ""),
            employee["patient_id"],
            address,
            employee.get("date_of_birth", ""),
            "",
            "",
            "Referral"
        )

        # Refresh profile to include relationships (e.g. lists) after creation
        if profile:
            refreshed = self.klaviyo.get_profile_by_email(employee["email"]) 
            if refreshed:
                return refreshed[0]
        return profile

    def build_address(self, customer_data, source):
        """
        Build address dictionary based on source format.
        Extracted from filter_sales.py:124-136

        Args:
            customer_data (dict): Customer data from source
            source (str): Data source

        Returns:
            dict: Standardized address dictionary
        """
        if source == 'lightspeed':
            # Handle missing postcode
            if 'postal_postcode' not in customer_data or not customer_data['postal_postcode']:
                post_code = ""
            else:
                post_code = customer_data['postal_postcode']

            return {
                "address1": customer_data['postal_address_1'],
                "address2": customer_data['postal_address_2'],
                "city": customer_data['postal_city'],
                "region": customer_data['postal_state'],
                "zip": post_code,
                "country": "Australia" if customer_data['postal_country_id'] == "AU" else customer_data['postal_country_id'],
            }
        elif source == 'homebase':
            # TODO: Implement Homebase address format
            raise NotImplementedError("Homebase address format not yet implemented")
        else:
            raise ValueError(f"Unsupported address source: {source}")