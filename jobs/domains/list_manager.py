"""
ListManager Domain
Responsible for managing Klaviyo profile list memberships.
"""
import logging
from classes.api_client_klaviyo import KlaviyoAPI
from classes.config.klaviyo_config import KlaviyoConfig as Config

from utils.constants import DS_CUSTOMER_MASTER_LIST_ID


class ListManager:
    """Manages Klaviyo profile list operations."""

    def __init__(self):
        self.klaviyo = KlaviyoAPI(Config())

    def add_to_list(self, profile_id, list_id, check_suppression=True, profile=None):
        """
        Add profile to Klaviyo list if not suppressed.
        Extracted from filter_sales.py:189-194

        Args:
            profile_id (str): Klaviyo profile ID
            list_id (str): Klaviyo list ID
            check_suppression (bool): Whether to check if profile is suppressed
            profile (dict): Optional profile dict to check suppression

        Returns:
            bool: True if added, False if skipped
        """
        # Check suppression if requested
        if check_suppression and profile:
            if self.is_profile_suppressed(profile):
                logging.info(f"Profile {profile_id} is suppressed, skipping list addition")
                return False

        # Get current lists
        lists = self.klaviyo.get_by_url(
            profile.get('relationships', {}).get('lists', {}).get('links', {}).get('self')
        ) if profile else {'data': []}

        # Only add if not already in list
        if not any([lst['id'] == list_id for lst in lists.get('data', [])]):
            logging.info(f"Adding {profile_id} to list {list_id}")
            self.klaviyo.add_to_list(profile_id, list_id)
            return True
        else:
            logging.info(f"Profile {profile_id} already in list {list_id}")
            return False

    def remove_from_list(self, profile_id, list_id):
        """
        Remove profile from Klaviyo list.
        Extracted from filter_sales.py:148-150

        Args:
            profile_id (str): Klaviyo profile ID
            list_id (str): Klaviyo list ID

        Returns:
            bool: True if removed, False otherwise
        """
        logging.info(f"Removing {profile_id} from list {list_id}")
        self.klaviyo.remove_from_list(profile_id, list_id)
        return True

    def manage_lists(self, profile, add_to=None, remove_from=None):
        """
        Add to multiple lists and/or remove from multiple lists.

        Args:
            profile (dict): Klaviyo profile
            add_to (list): List of list IDs to add to
            remove_from (list): List of list IDs to remove from

        Returns:
            dict: Results of operations
        """
        results = {'added': [], 'removed': [], 'skipped': []}
        profile_id = profile['id']

        # Handle removals
        if remove_from:
            for list_id in remove_from:
                if self.remove_from_list(profile_id, list_id):
                    results['removed'].append(list_id)

        # Handle additions
        if add_to:
            for list_id in add_to:
                if self.add_to_list(profile_id, list_id, check_suppression=True, profile=profile):
                    results['added'].append(list_id)
                else:
                    results['skipped'].append(list_id)

        return results

    def remove_from_ds_customer_list_if_present(self, profile):
        """
        Remove profile from DS Customer Master List if they're in it.
        Extracted from filter_sales.py:148-150

        Args:
            profile (dict): Klaviyo profile

        Returns:
            bool: True if removed, False if not in list
        """
        lists = self.klaviyo.get_by_url(profile['relationships']['lists']['links']['self'])

        if DS_CUSTOMER_MASTER_LIST_ID in [lst['id'] for lst in lists['data']]:
            return self.remove_from_list(profile['id'], DS_CUSTOMER_MASTER_LIST_ID)

        return False

    def is_profile_suppressed(self, profile):
        """
        Check if profile is suppressed (opted out of marketing).
        Extracted from filter_sales.py:184-187

        Args:
            profile (dict): Klaviyo profile

        Returns:
            bool: True if suppressed, False otherwise
        """
        try:
            suppression = (
                profile.get('attributes', {})
                .get('subscriptions', {})
                .get('email', {})
                .get('marketing', {})
                .get('suppression', [])
            )
            return bool(suppression)
        except (KeyError, AttributeError):
            return False
        
    def add_if_missing(self, profile_id, list_id):
        lists = self.klaviyo.get_lists_for_profile(profile_id)
        list_ids = [l["id"] for l in lists]

        if list_id not in list_ids:
            logging.info(f"Adding {profile_id} to {list_id}")
            self.klaviyo.add_to_list(profile_id, list_id)