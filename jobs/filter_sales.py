from classes.api_client_lightspeed import LightspeedAPI
from classes.api_client_klaviyo import KlaviyoAPI
from classes.config import Config

from jobs.get_lightspeed_sales_to_klaviyo import GetLightspeedSales

import logging

class FilterSales:

    def __init__(self):
        self.lightspeed = LightspeedAPI(Config())
        self.get_lightspeed_sales = GetLightspeedSales()
        self.klaviyo = KlaviyoAPI(Config())

        self.registers = self.lightspeed.get_registers()
        self.customer_groups = self.lightspeed.get_customer_groups()
        self.sales = self.get_lightspeed_sales.fetch_sales("2025-08-20", "2025-08-21")
        self.id1 = '51cb055d-8e80-47c7-b6ac-55c1bafe60db'
        self.id2 = '4861e751-ee9a-4ca8-a84d-a302b6169393'
        self.id3 = 'eea58f8d-45a3-ea3a-6f26-cf87e1da1591'

        self.DS_CUSTOMER_MASTER_LIST_ID = "V3s9Uu"
        self.MASTER_CUSTOMER_LIST_ID = "Yd9Dcu"
    

    def filter_sales_by_product(self):
        filtered_sales = [sale for sale in self.sales if any([line_item['product_id'] in [self.id1, self.id2, self.id3] for line_item in sale['line_items']])]
        total_filtered_sales = len(filtered_sales)
        logging.info(f"Total sales filtered by product IDs {self.id1} and {self.id2}: {total_filtered_sales}")

        for index, sale in enumerate(filtered_sales):
            try:
                logging.info(f"{"*" * 50}\n")
                logging.info(f"Processing Sale {sale['id']} - {sale['receipt_number']} {index + 1}/{filtered_sales}")
                sale['outlet'] = next((register for register in self.registers if register['id'] == sale['register_id']), {"name": "Unknown Outlet"})

                # Get Customer Information
                customer = self.lightspeed.get_customer_by_id(sale['customer_id'])['data']
                logging.info(f"{customer['first_name']}, {customer['last_name']}, {customer['email']}, {sale['receipt_number']}, {sale['created_at']}")
                if customer['email'] == "" or customer['email'] is None:
                    logging.warning(f"Skipping Sale {sale['id']} - {sale['receipt_number']} as customer email is missing")
                    continue
                # Get Klaviyo Profile
                klaviyo_profile = self.klaviyo.get_profile_by_email(customer['email'])
                if not klaviyo_profile:
                    logging.info(f"No Klaviyo Profile Found for {customer['email']}, creating new profile")
                    if 'postal_postcode' not in customer or not customer['postal_postcode']:
                        post_code = ""
                    else:
                        post_code = customer['postal_postcode']
                    
                    address = {
                        "address1": customer['postal_address_1'],
                        "address2": customer['postal_address_2'],
                        "city": customer['postal_city'],
                        "region": customer['postal_state'],
                        "zip": post_code,
                        "country": "Australia" if customer['postal_country_id'] == "AU" else customer['postal_country_id'],
                    }

                    # customer['customer_group_id]
                    customer_group_name = next((group['name'] for group in self.customer_groups if group['id'] == customer['customer_group_id']), "Unknown")

                    klaviyo_profile = self.klaviyo.create_profile(customer['email'], customer['first_name'], customer['last_name'], customer['phone'], customer['mobile'], customer['customer_code'], address, customer['date_of_birth'], customer_group_name, customer['company_name'], "CPAP Direct")
                    
                else:
                    klaviyo_profile = klaviyo_profile[0]
                    lists = self.klaviyo.get_by_url(klaviyo_profile['relationships']['lists']['links']['self'])
                    # Remove from DS Customer Master List if they are in it
                    if self.DS_CUSTOMER_MASTER_LIST_ID in [lst['id'] for lst in lists['data']]:
                        logging.info(f"Removing {klaviyo_profile['id']} from DS Customer Master List")
                        self.klaviyo.remove_from_list(klaviyo_profile['id'], self.DS_CUSTOMER_MASTER_LIST_ID)

                #Add Event to Klaviyo Profile - 
                #Name - Post Study Consult
                #Date and Time - Transaction Date of Sale
                #Detail = LS SKU Description
                #Detail = LS Outlet
                #Detail = LS Receipt Number
                sku_decs = []
                for line_item in sale['line_items']:
                    if line_item['product_id'] in [self.id1, self.id2, self.id3]:
                        item_description = self.lightspeed.get_product_by_id(line_item['product_id'])
                        sku_decs.append(item_description['name'])

                #Sale[register_id] is the register id, which can be used to get the outlet name
                event_data = {
                    "data": {
                        "type": "event",
                        "attributes": {
                            "unique_id": sale['id'],
                            "metric": {
                                "data": {
                                    "type": "metric",
                                    "attributes": {
                                        "name": "CPAP Trial"
                                    }
                                }
                            },
                            "properties": {
                                "LS SKU Description": sku_decs,
                                "LS Outlet": sale['outlet']['name'],
                                "LS Receipt Number": sale['receipt_number']
                            },
                            "time": sale['created_at'],
                            "profile": {
                                "data": {
                                    "type": "profile",
                                    "id": klaviyo_profile['id']
                                }
                            }
                        },
                    }
                }

                response = self.klaviyo.create_event(event_data)

                # If profile is not suppressed -
                if 'subscriptions' in klaviyo_profile['attributes'] and 'email' in klaviyo_profile['attributes']['subscriptions'] and 'marketing' in klaviyo_profile['attributes']['subscriptions']['email'] and 'suppression' in klaviyo_profile['attributes']['subscriptions']['email']['marketing'] and klaviyo_profile['attributes']['subscriptions']['email']['marketing']['suppression']:
                    logging.info(f"Profile {klaviyo_profile['id']} is suppressed, skipping list addition")
                    continue

                # If profile is not in " CPAP Master List " list, add them
                lists = self.klaviyo.get_by_url(klaviyo_profile['relationships']['lists']['links']['self'])

                if not any([lst['id'] == self.MASTER_CUSTOMER_LIST_ID for lst in lists['data']]):
                    logging.info(f"Adding {klaviyo_profile['id']} to CPAP Master List")
                    self.klaviyo.add_to_list(klaviyo_profile['id'], self.MASTER_CUSTOMER_LIST_ID)


            except Exception as e:
                logging.error(f"Error processing sale {sale['id']} - {sale['receipt_number']}: {e}")
                continue

        logging.info("Cpap Trial Processing Completed")
        return filtered_sales