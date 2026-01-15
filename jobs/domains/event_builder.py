"""
EventBuilder Domain
Responsible for building Klaviyo event payloads for different sync types.
"""
import logging
from classes.api_client_lightspeed import LightspeedAPI
from classes.config.klaviyo_config import KlaviyoConfig as Config


class EventBuilder:
    """Builds flexible Klaviyo event payloads for different sync types."""

    def __init__(self):
        self.lightspeed = LightspeedAPI(Config())

    def build_event(self, event_name, profile_id, properties, timestamp, unique_id):
        """
        Generic event builder.

        Args:
            event_name (str): Name of the Klaviyo metric/event
            profile_id (str): Klaviyo profile ID
            properties (dict): Event properties
            timestamp (str): Event timestamp
            unique_id (str): Unique identifier to prevent duplicates

        Returns:
            dict: Klaviyo event payload
        """
        return {
            "data": {
                "type": "event",
                "attributes": {
                    "unique_id": unique_id,
                    "metric": {
                        "data": {
                            "type": "metric",
                            "attributes": {
                                "name": event_name
                            }
                        }
                    },
                    "properties": properties,
                    "time": timestamp,
                    "profile": {
                        "data": {
                            "type": "profile",
                            "id": profile_id
                        }
                    }
                },
            }
        }

    def build_sale_event(self, sale, profile_id, event_name, sku_list, outlet_name):
        """
        Build event for sales transactions.
        Extracted from filter_sales.py:152-200

        Args:
            sale (dict): Sale data from Lightspeed
            profile_id (str): Klaviyo profile ID
            event_name (str): Name of the event
            sku_list (list): List of SKUs to include
            outlet_name (str): Store outlet name

        Returns:
            dict: Klaviyo event payload
        """
        # Get product descriptions for matching SKUs
        sku_descriptions = self.get_product_descriptions(
            sale.get("line_items", []),
            sku_list
        )

        # Build properties
        properties = {
            "LS SKU Description": sku_descriptions,
            "LS Outlet": outlet_name,
            "LS Receipt Number": sale['receipt_number']
        }

        # Build event
        return self.build_event(
            event_name=event_name,
            profile_id=profile_id,
            properties=properties,
            timestamp=sale['created_at'],
            unique_id=sale['id']
        )

    def build_patient_event(self, patient, profile_id, event_name, source='Homebase'):
        """
        Build event for patient registration (same pattern as build_sale_event).

        Converts patient registration from Homebase into a Klaviyo event,
        following the exact same pattern as sales events for consistency.

        Args:
            patient (dict): Patient data from Homebase
            profile_id (str): Klaviyo profile ID
            event_name (str): Name of the event (e.g., "Patient Registered")
            source (str): Source system name (default: "Homebase")

        Returns:
            dict: Klaviyo event payload

        Example:
            event = builder.build_patient_event(
                patient=homebase_patient,
                profile_id="01ABC123",
                event_name="Patient Registered",
                source="Homebase"
            )
        """
        # Build properties for patient event
        properties = {
            "Patient ID": patient.get("patient_id", ""),
            "Source": source,
            "Patient Name": f"{patient.get('name', {}).get('first', '')} {patient.get('name', {}).get('last', '')}",
            "Registration Date": patient.get("created", "")
        }

        # Use the generic build_event method (same pattern as build_sale_event)
        return self.build_event(
            event_name=event_name,
            profile_id=profile_id,
            properties=properties,
            timestamp=patient.get("created", ""),
            unique_id=patient.get("patient_id", "")
        )

    def build_homebase_event(self, patient, profile_id):
        """
        Legacy method - use build_patient_event() instead.
        Kept for backward compatibility.
        """
        return self.build_patient_event(
            patient=patient,
            profile_id=profile_id,
            event_name="Added to Homebase",
            source="Homebase"
        )

    def get_product_descriptions(self, line_items, sku_list):
        """
        Get product names from line items matching SKU list.
        Extracted from filter_sales.py:152-160

        Args:
            line_items (list): Sale line items
            sku_list (list): List of SKUs to match

        Returns:
            list: Product descriptions
        """
        sku_descriptions = []

        for line_item in line_items:
            if line_item.get('product_id') in sku_list:
                item_description = self.lightspeed.get_product_by_id(line_item['product_id'])
                sku_descriptions.append(item_description['name'])

        return sku_descriptions