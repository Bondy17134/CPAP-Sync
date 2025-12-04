"""
SalesFilter Domain
Responsible for filtering sales based on SKUs or config-driven rules.
"""
import logging


class SalesFilter:
    """Filters sales using SKU lists or config-driven rules."""

    def __init__(self, config_source='hardcoded'):
        """
        Initialize filter with config source.

        Args:
            config_source (str): 'hardcoded', 'json', or 'database'
        """
        self.config_source = config_source
        self.configs = self._load_configs()

    def _load_configs(self):
        """
        Load filter configurations.
        TODO: Load from database or JSON file in the future.
        For now, returns hardcoded configs.
        """
        return {
            'cpap_machines': {
                'skus': [
                    '5a6c550a-f6d2-4cfc-acac-cf52cd40e33c',
                    'd36c1ae6-f589-4ea0-aa52-e840a534a57f',
                    '023c72a6-e9f1-11ea-e2fd-7ef06fb09ded',
                    'b9e4ecea-f7f0-6690-557f-c6ad904a6096',
                    '0af7b240-abf1-11e8-eddc-6fcdd9dfd322',
                    '023c72a6-e9f1-11ea-e2fd-7ef0f9eba67b',
                    'd022c988-3e18-6a80-3888-3c37150aeee3',
                    '0f4c1897-c4ae-4945-b972-b5e3e9edf798',
                    '06503ad6-b624-a1b9-6c75-3790f5d5c1ad',
                    '0af7b240-abf1-11e7-eddc-b886d623e6f6',
                    '95bdfa20-f878-4798-6521-51fe37fbf6c3',
                    'f73dae26-d84f-4b7a-8442-ee921c8305c1',
                    '5b619608-a17a-7915-5f79-c4f4adf35a29'
                ],
                'event_name': 'CPAP Machine Purchase',
                'category_name': 'CPAP Machine'
            },
            'cpap_trials': {
                'skus': [
                    '51cb055d-8e80-47c7-b6ac-55c1bafe60db',
                    '4861e751-ee9a-4ca8-a84d-a302b6169393',
                    'eea58f8d-45a3-ea3a-6f26-cf87e1da1591'
                ],
                'event_name': 'CPAP Trial',
                'category_name': 'CPAP Trial'
            },
            'post_study_consults': {
                'skus': [
                    '56f6e5c4-fab1-d058-2114-bbcf49f5586c',
                    'ab842638-8c2d-4c00-aabd-f62777614008'
                ],
                'event_name': 'Post Study Consult',
                'category_name': 'Post Study Consult'
            },
            'sleep_studies': {
                'skus': [
                    '56f6e5c4-fab1-d058-2114-bbcf49f5586c',
                    '65390a0f-8e01-8fae-5be6-9e4ffac41d79',
                    '5ccd6337-dcfb-4d26-8b00-1279c344a36a',
                    '857337ed-9617-4ab1-8728-7e8eda80b0bb',
                    '0379490a-35b6-4f17-9b66-5556f3b8ac4c'
                ],
                'event_name': 'Sleep Study',
                'category_name': 'Sleep Study'
            },
        }

    def filter_by_skus(self, sales, sku_list):
        """
        Filter sales containing specific SKUs.
        Extracted from filter_sales.py:63-78

        Args:
            sales (list): List of sale dictionaries
            sku_list (list): List of SKU IDs to filter for

        Returns:
            list: Filtered sales
        """
        filtered = []

        for sale in sales:
            line_items = sale.get("line_items", [])
            if not line_items:
                continue

            # Return sale if ANY line item matches the SKU list
            if any(
                line_item.get("product_id") in sku_list
                for line_item in line_items
            ):
                filtered.append(sale)

        logging.info(f"Filtered {len(filtered)} sales from {len(sales)} total sales")
        return filtered

    def filter_by_config(self, sales, sync_type):
        """
        Filter using config for the given sync type.

        Args:
            sales (list): List of sales
            sync_type (str): Type of sync ('cpap_machines', 'cpap_trials', etc.)

        Returns:
            list: Filtered sales
        """
        config = self.get_filter_config(sync_type)
        return self.filter_by_skus(sales, config['skus'])

    def get_filter_config(self, sync_type):
        """
        Load SKUs and config for this sync type.

        Args:
            sync_type (str): Type of sync

        Returns:
            dict: Config dictionary with 'skus', 'event_name', 'category_name'
        """
        if sync_type not in self.configs:
            raise ValueError(f"Unknown sync type: {sync_type}")

        return self.configs[sync_type]