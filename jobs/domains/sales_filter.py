"""
SalesFilter Domain
Responsible for filtering sales based on SKUs or config-driven rules.
"""
import logging
from typing import Optional
from supabase import Client


class SalesFilter:
    """Filters sales using SKU lists or config-driven rules."""

    def __init__(self, config_source='hardcoded', supabase_client: Optional[Client] = None):
        """
        Initialize filter with config source.

        Args:
            config_source (str): 'hardcoded' or 'supabase'
            supabase_client (Client): Supabase client instance (required if config_source='supabase')
        """
        self.config_source = config_source
        self.supabase_client = supabase_client
        self.configs = self._load_configs()

    def _load_configs(self):
        """
        Load filter configurations from either hardcoded values or Supabase.

        Returns:
            dict: Configuration dictionary keyed by sync_type
        """
        if self.config_source == 'supabase':
            return self._load_from_supabase()
        else:
            return self._load_hardcoded_configs()

    def _load_from_supabase(self):
        """
        Load configurations from Supabase product_configs table.

        Returns:
            dict: Configuration dictionary
        """
        if not self.supabase_client:
            raise ValueError("Supabase client is required when config_source='supabase'")

        resp = self.supabase_client.table('product_configs').select('*').execute()

        configs = {}
        for row in resp.data:
            configs[row['sync_type']] = {
                'skus': row['skus'],  # Already a list from JSONB
                'event_name': row['event_name'],
                'category_name': row['category_name']
            }

        logging.info(f"Loaded {len(configs)} product configs from Supabase")
        return configs

    def _load_hardcoded_configs(self):
        """
        Minimal fallback configuration.
        For production use, load configs from Supabase instead.

        Returns:
            dict: Empty configuration dictionary
        """
        logging.warning("Using empty hardcoded configs - configure product_configs in Supabase!")
        return {}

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