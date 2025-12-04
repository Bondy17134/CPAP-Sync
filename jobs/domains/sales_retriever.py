"""
SalesRetriever Domain
Responsible for fetching sales data from external sources.

This domain handles retrieving sales/transaction data from various POS systems.
Currently supports Lightspeed, designed to support additional sources in the future.
"""
import logging
from jobs.get_lightspeed_sales_to_klaviyo import GetLightspeedSales


class SalesRetriever:
    """Retrieves sales from various sources with flexible date ranges."""

    def __init__(self):
        """
        Initialize the SalesRetriever.

        Sets up API clients for different sales sources.
        Currently only Lightspeed is active.
        """
        self.lightspeed_fetcher = GetLightspeedSales()

    def get_sales(self, source, start_date, end_date):
        """
        Get sales from any source.

        Args:
            source (str): Source name ('lightspeed', 'homebase', etc.)
            start_date (str): Start date in format "YYYY-MM-DD"
            end_date (str): End date in format "YYYY-MM-DD"

        Returns:
            list: List of sale dictionaries
        """
        if source.lower() == 'lightspeed':
            return self.get_sales_from_lightspeed(start_date, end_date)
        else:
            raise ValueError(f"Unsupported sales source: {source}")

    def get_sales_from_lightspeed(self, start_date, end_date):
        """
        Fetch sales transactions from Lightspeed POS system.

        Retrieves all sales/transactions within the specified date range.
        Each sale includes line items, customer info, and payment details.

        Args:
            start_date (str): Start date in format "YYYY-MM-DD"
            end_date (str): End date in format "YYYY-MM-DD"

        Returns:
            list: List of sale dictionaries with structure:
                - id: Sale unique identifier
                - receipt_number: Human-readable receipt number
                - customer_id: Customer who made purchase
                - line_items: List of products purchased
                - created_at: Timestamp of sale
                - register_id: Which outlet/register processed sale

        Example:
            sales = retriever.get_sales_from_lightspeed("2025-01-01", "2025-01-31")
        """
        logging.info(f"Fetching sales from Lightspeed: {start_date} to {end_date}")
        sales = self.lightspeed_fetcher.fetch_sales(start_date, end_date)
        logging.info(f"Retrieved {len(sales)} sales from Lightspeed")
        return sales

    def get_sales_from_homebase(self, start_date, end_date):
        """
        Fetch sales from Homebase (placeholder - not yet implemented).

        TODO: Implement when Homebase sales data becomes available.
        Currently just calls Lightspeed as a placeholder.

        Args:
            start_date (str): Start date in format "YYYY-MM-DD"
            end_date (str): End date in format "YYYY-MM-DD"

        Returns:
            list: List of sale dictionaries
        """
        # TODO: Replace with actual Homebase sales fetching
        logging.info(f"Fetching sales from Homebase: {start_date} to {end_date}")
        sales = self.lightspeed_fetcher.fetch_sales(start_date, end_date)
        logging.info(f"Retrieved {len(sales)} sales from Homebase")
        return sales