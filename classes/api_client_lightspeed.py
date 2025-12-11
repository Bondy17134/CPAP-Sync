import requests
import logging
import aiohttp
import asyncio

"""
Purpose: Handles ALL communication with Lightspeed Retail POS API

  What it does:
  - Authenticates with Lightspeed using bearer token
  - Fetches sales data with date ranges
  - Gets customer information by ID
  - Gets product details by ID
  - Gets register/outlet information
  - Handles pagination for large datasets
"""
class LightspeedAPI:
    def __init__(self, config):
        self.token = config.lightspeed_klaviyo_token
        self.base_url = config.lightspeed_klaviyo_url

    def search_with_pagination(self, endpoint, params):
        offset = 0
        params['offset'] = offset
        all_data = []
        while True:
            #logging.info(f"Fetching next set of {params['type']} data with offset {offset}")
            response = requests.get(f"{self.base_url}/{endpoint}", headers={"Authorization": f"Bearer {self.token}"}, params=params).json()
            all_data.extend(response['data'])

            if not response['page_info']['has_next_page']:
                break

            offset += 1000
            params['offset'] = offset
            logging.info(f"Fetching next set of {params['type']} data with offset {offset}")

        return all_data

    def get_customer_groups(self):
        url = f"{self.base_url}/customer_groups"
        response = requests.get(url, headers={"Authorization": f"Bearer {self.token}"})
        
        return response.json()['data']
    
    def get_registers(self):
        url = f"{self.base_url}/registers"
        response = requests.get(url, headers={"Authorization": f"Bearer {self.token}"})
        
        return response.json()['data']
       
    def get_product_by_id(self, product_id):
        url = f"{self.base_url}/products/{product_id}"
        response = requests.get(url, headers={"Authorization": f"Bearer {self.token}"}).json()
        return response['data']
    
    def get_customer_by_id(self, customer_id):
        url = f"{self.base_url}/customers/{customer_id}"
        response = requests.get(url, headers={"Authorization": f"Bearer {self.token}"}).json()
        if 'email' in response['data'] and response['data']['email']:
            response['data']['email'] = response['data']['email'].strip().lower()
        return response
      
    def get_products(self):
        params = {'type': 'products', 'page_size': 1000}
        products = self.search_with_pagination("search", params)
        products.append({"id": "b8ca3a65-01f1-11e4-fbb5-36fabe52081c", "name": "Discount", "variant_name": "Discount", "handle": "vend-discount", "sku": "vend-discount", "supplier_code": "None", "source": "CPAP Direct", "account_code": "CPAPDIRECT", "brand": "CPAP Direct"})
        #Reduce products only to the data we need
        wanted_keys = ['id', 'name', 'variant_name', 'handle', 'sku', 'supplier_code', 'source', 'account_code', 'brand']
        #products = [{key: product[key] for key in wanted_keys} for product in products]
        return {product['id']: product for product in products}
    
    def get_sales(self, date_from, date_to, override_id = ''):
        if override_id != '':
            #For Testing specific sales
            if type(override_id) == str:
                params = {'type': 'sales', '_id': override_id}
                sales = self.search_with_pagination("search", params)
            
            if type(override_id) == list:
                sales = []
                for id in override_id:
                    params = {'type': 'sales', '_id': id}
                    sales.extend(self.search_with_pagination("search", params))
        else:
            sales = []
            params = {'type': 'sales', 'date_from': f'{date_from}T14:00:00Z', 'date_to': f'{date_to}T14:00:00Z', 'page_size': 1000, 'offset':0, 'status': 'closed'}
            sales = self.search_with_pagination("search", params)

            params['status'] = 'ONACCOUNT'
            params['offset'] = 0
            on_account_sales = self.search_with_pagination("search", params)
            sales.extend(on_account_sales)

            params['status'] = 'ONACCOUNT_CLOSED'
            params['offset'] = 0
            on_account_closed_sales = self.search_with_pagination("search", params)
            sales.extend(on_account_closed_sales)
            
        return sales
    
    async def get_customer(self, session, customer_id):
        url = f"{self.base_url}/customers/{customer_id}"
        async with session.get(url, headers={"Authorization": f"Bearer {self.token}"}) as response:
            return await response.json()

    async def _get_customers_from_sales_async(self, sales):
        connector = aiohttp.TCPConnector(ssl=False)

        async with aiohttp.ClientSession(connector=connector, headers={"Authorization": f"Bearer {self.token}"}) as session:
            tasks = [self.get_customer(session, sale['customer_id']) for sale in sales]
            customers = await asyncio.gather(*tasks) 
            #change to return a list of just emails
            return [customer['data']['email'] for customer in customers if customer and 'email' in customer ['data'] and customer['data']['email'] != '']

    def get_customers_from_sales(self, sales):
        return asyncio.run(self._get_customers_from_sales_async(sales))