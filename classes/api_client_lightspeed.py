import requests
import logging
import aiohttp
import asyncio
import datetime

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
        # Klaviyo Sync Config
        self.klaviyo_token = config.lightspeed_klaviyo_token
        self.klaviyo_base_url = config.lightspeed_klaviyo_url
        # MYOB Sync Config
        self.myob_token = config.lightspeed_myob_token
        self.myob_base_url = config.lightspeed_myob_url

    """
    Klaviyo Sync Functions
    """
    def search_with_pagination(self, endpoint, params):
        offset = 0
        params['offset'] = offset
        all_data = []
        while True:
            #logging.info(f"Fetching next set of {params['type']} data with offset {offset}")
            response = requests.get(f"{self.klaviyo_base_url}/{endpoint}", headers={"Authorization": f"Bearer {self.klaviyo_token}"}, params=params).json()
            all_data.extend(response['data'])

            if not response['page_info']['has_next_page']:
                break

            offset += 1000
            params['offset'] = offset
            logging.info(f"Fetching next set of {params['type']} data with offset {offset}")

        return all_data

    def get_customer_groups(self):
        url = f"{self.klaviyo_base_url}/customer_groups"
        response = requests.get(url, headers={"Authorization": f"Bearer {self.klaviyo_token}"})
        
        return response.json()['data']
    
    def get_registers(self):
        url = f"{self.klaviyo_base_url}/registers"
        response = requests.get(url, headers={"Authorization": f"Bearer {self.klaviyo_token}"})
        
        return response.json()['data']
       
    def get_product_by_id(self, product_id):
        url = f"{self.klaviyo_base_url}/products/{product_id}"
        response = requests.get(url, headers={"Authorization": f"Bearer {self.klaviyo_token}"}).json()
        return response['data']
    
    def get_customer_by_id(self, customer_id):
        url = f"{self.klaviyo_base_url}/customers/{customer_id}"
        response = requests.get(url, headers={"Authorization": f"Bearer {self.klaviyo_token}"}).json()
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
        url = f"{self.klaviyo_base_url}/customers/{customer_id}"
        async with session.get(url, headers={"Authorization": f"Bearer {self.klaviyo_token}"}) as response:
            return await response.json()

    async def _get_customers_from_sales_async(self, sales):
        connector = aiohttp.TCPConnector(ssl=False)

        async with aiohttp.ClientSession(connector=connector, headers={"Authorization": f"Bearer {self.klaviyo_token}"}) as session:
            tasks = [self.get_customer(session, sale['customer_id']) for sale in sales]
            customers = await asyncio.gather(*tasks) 
            #change to return a list of just emails
            return [customer['data']['email'] for customer in customers if customer and 'email' in customer ['data'] and customer['data']['email'] != '']

    def get_customers_from_sales(self, sales):
        return asyncio.run(self._get_customers_from_sales_async(sales))
    
    """
    MYOB Sync Functions
    """
    def get_suppliers(self):
        response = requests.get(f"{self.myob_base_url}/suppliers?page_size=1000", headers={"Authorization": f"Bearer {self.myob_token}"}).json()
        return response['data']
        
    def get_sale_by_id_old_endpoint(self, sale_id):
        
        response = requests.get(f"https://cpapdirect.retail.lightspeed.app/api/register_sales/{sale_id}", headers={"Authorization": f"Bearer {self.myob_token}"}).json()['register_sales'][0]
        return response
        
    def get_sale_id_by_receipt(self, receipt_number):
        
        response = requests.get(f"{self.myob_base_url}/search?type=sales&invoice_number={receipt_number}", headers={"Authorization": f"Bearer {self.myob_token}"}).json()
        data = response['data']
        
        if len(data) > 1:
            print("Multiple Sales Found:")
            for i, sale in enumerate(data):
                print(f"{i}: {sale['id']}")
            item = input(f"Multiple Sales Found, please enter index:")
            return data[int(item)]['id']
        return data[0]['id']
    
    def get_product_inventory(self, product_id):
        response = requests.get(f"{self.myob_base_url}/products/{product_id}", headers={"Authorization": f"Bearer {self.myob_token}"}).json()
        return response['data']
        
        
    def DEV_get_product_inventory_for_outlet(self, product_id, outlet_id):
        response = requests.get(f"https://cpapsandbox.retail.lightspeed.app/api/2.0/products/{product_id}/inventory", headers={"Authorization": f"Bearer {self.myob_token}"}).json()
        
        #Filter out the outlet we want in the json object
        return next(filter(lambda x: x['outlet_id'] == outlet_id, response['data']))['current_amount']

    def get_product_inventory_for_outlet(self, product_id, outlet_id):
        response = requests.get(f"{self.myob_base_url}/products/{product_id}/inventory", headers={"Authorization": f"Bearer {self.myob_token}"}).json()
        
        #Filter out the outlet we want in the json object
        return next(filter(lambda x: x['outlet_id'] == outlet_id, response['data']))['current_amount']
    
    def update_product_inventory(self, product_id, outlet_id, inventory_level):
        
        payload = {
        "details": {
            "inventory": [{
                "outlet_id": outlet_id,
                "current_amount": inventory_level
                }
            ]}
        }
        
        response = requests.put(f"https://cpapdirect.retail.lightspeed.app/api/2.1/products/{product_id}", headers={"Authorization": f"Bearer {self.myob_token}"}, json=payload)
        return response
    
    def transfer_product_inventory(self, product_id, from_outlet_id, from_inventory_level, to_outlet_id, to_inventory_level):
        
        payload = {
        "details": {
            "inventory": [{
                "outlet_id": from_outlet_id,
                "current_amount": from_inventory_level
                },
                {
                "outlet_id": to_outlet_id,
                "current_amount": to_inventory_level
                }
            ]}
        }
        
        response = requests.put(f"https://cpapdirect.retail.lightspeed.app/api/2.1/products/{product_id}", headers={"Authorization": f"Bearer {self.token}"}, json=payload)
        return response

    def check_payment_exists(self, payment_id):
        response = requests.get(f"{self.myob_base_url}/payments/{payment_id}", headers={"Authorization": f"Bearer {self.myob_token}"})
        
        if response.status_code == 404:
            return False
        else:
            return True
    
    

    def convert_myob_payment_to_lightspeed(self, payment_type):
        
        #Grabbed from API - Convert to call?
        payment_types = [
        {
            "id": "1a750968-3684-467c-a536-a98806489024",
            "name": "zzz MYOB EFT",
            "payment_type_id": 1
        },
        {
            "id": "48960e16-7f93-4ae1-a2ac-ce07bb75c7dd",
            "name": "zzz MYOB EZIDEBIT",
            "payment_type_id": 1
        },
        {
            "id": "8684372f-100d-4588-8709-df60b6932c30",
            "name": "zzz MYOB CENTREPAY",
            "payment_type_id": 1
        }
        
    ]
        
        if payment_type == "EFT":
            lightspeed_name = "zzz MYOB EFT"

        elif payment_type == "EZIDEBIT":
            lightspeed_name = "zzz MYOB EZIDEBIT"

        elif payment_type == "CTRLINK":
            lightspeed_name = "zzz MYOB CENTREPAY"
  
        else:
            
            raise Exception(f"Payment type {payment_type} not encountered for in MYOB")
        
        return next(filter(lambda x: x['name'] == lightspeed_name, payment_types))

    def DEV_convert_myob_payment_to_lightspeed(self, payment_type):
        
        #Grabbed from API - Convert to call?
        payment_types = [
        {
            "id": "15d84b6a-1b4c-4bf0-8ab5-a806d0895e7c",
            "name": "Cash",
        
            "payment_type_id": 1
        },
        {
            "id": "d658e448-10fb-41f5-b42c-2b5fd594298c",
            "name": "Store Credit",
            "payment_type_id": 121
        },
        {
            "id": "eec69ba3-3310-4fee-b942-3955c1310164",
            "name": "EFTPOS",
            "payment_type_id": 3
        },
        {
            "id": "73ca438b-6a02-4504-9c1d-dd145240ad3e",
            "name": "zzz MYOB EFTPOS",
            "payment_type_id": 1
        },
        {
            "id": "6bb87a28-d5b4-4eaa-a2b7-5dfd04d9be09",
            "name": "zzz MYOB EZIDEBIT",
            "payment_type_id": 1
        },
        {
            ""
        }
        
    ]
        
        if payment_type == "CASH":
            lightspeed_name = "Cash"

        elif payment_type == "EFTPOS":
            lightspeed_name = "EFTPOS"
        else:
            raise Exception(f"Payment type {payment_type} not encountered for in MYOB")
        
        return next(filter(lambda x: x['name'] == lightspeed_name, payment_types))

    def update_sale(self, sale):
        response = requests.post(f"https://cpapdirect.retail.lightspeed.app/api/register_sales", headers={"Authorization": f"Bearer {self.myob_token}"}, json=sale)
        debug_data = response.json()

        return response

    def update_customer(self, customer_id, customer_data):
        response = requests.put(f"{self.myob_base_url}/customers/{customer_id}", headers={"Authorization": f"Bearer {self.myob_token}"}, json=customer_data)
        return response

    def DEV_convert_branch_to_outlet(self, branch):
        #  #Ballarat - 0665b57a-9e14-11ef-fec5-539c81b6f98f
        #Chermside - 0665b57a-9e14-11ef-fec5-539c30fbc069
        #Ipswich - 0665b57a-9e14-11ef-fec5-539c5750f635
        #Mascot - 0665b57a-9e14-11ef-fec5-539c70189bbe
        #MTG - 06756564-e213-11ef-ee3e-23cb80f52ce4
        #Toowoomba - 0665b57a-9e14-11ef-fec5-539c646dc1a0
        
        branches = {
            "TOOWOSTORE": "0665b57a-9e14-11ef-fec5-539c646dc1a0",
            "BALLASTORE": "0665b57a-9e14-11ef-fec5-539c81b6f98f",
            "CHERMSTORE": "0665b57a-9e14-11ef-fec5-539c30fbc069",
            "IPSWISTORE": "0665b57a-9e14-11ef-fec5-539c5750f635",
            "MASCOSTORE": "0665b57a-9e14-11ef-fec5-539c70189bbe",
            "MTGRASTORE": "06756564-e213-11ef-ee3e-23cb80f52ce4",
            "DC BUNDALL": "0665b57a-9e14-11ef-fec5-f25e62c8797e"
        }
        
        return branches[branch]
    
    def convert_branch_to_outlet(self, branch):
        
        
        #If the last 4 letters of the branch are "-DVA" then return the DVA outlet
        if branch.endswith("-DVA"):
            return "02918194-9af1-11ec-f391-f8e45f77889d"
                
        branches = {
            "ADELASTORE": "0af7b240-abf1-11e8-eddc-8b3ee170bd8e",
            "BALLASTORE":"0af7b240-abf1-11e7-eddc-c9a77da8f694",
            "BENDISTORE":"02918194-9af1-11ed-e3db-7ffc950c8fb5",
            "BILOESTORE":"02918194-9af1-11ec-e98e-729382935aba",
            "CAIRNSTORE":"06f2e29c-25f1-11ee-ea12-7851f71ff141",
            "CANBESTORE":"06f2e29c-25f1-11ed-efde-c3c4839b5043",
            "CHERMSTORE":"b8ca3a65-01f1-11e4-fbb5-3cd4d0a4e59f",
            "DVA MOBILE":"02918194-9af1-11ec-f391-f8e45f77889d",
            "GEELOSTORE":"06a3b11e-22f1-11f0-eacd-02c0098de1de",
            "GLADSTORE":"0af7b240-abf1-11e9-fb5b-eb0de99fc64d",
            "GLADSSTORE":"0af7b240-abf1-11e9-fb5b-eb0de99fc64d",
            "GOLDCSTORE":"dc85058a-a6f1-11e5-e112-310bd7c44ef6",
            "DC BUNDALL":"0af7b240-abf1-11e8-eddc-68a94cb1cd2f",
            "GOSFOSTORE":"023c72a6-e9f1-11ea-e2fd-da1d44a9a763",
            "HERVESTORE":"0281490b-76f1-11eb-fdc3-cfe348ce432b",
            "IPSWISTORE":"0adaafb3-65f1-11e5-fb60-b8339cfe029f",
            "MACKASTORE":"02918194-9af1-11ed-f391-4825af424ada",
            "MAROOSTORE":"b8ca3a65-011c-11e4-fbb5-36fa05f31eb7",
            "MASCOSTORE":"b8ca3a65-01f1-11e4-fbb5-3cd55f5b788f",
            "MORAYFSTORE":"0a78fa61-53f1-11e6-fc70-27e0dfbe10ac",
            "MORAYSTORE":"0a78fa61-53f1-11e6-fc70-27e0dfbe10ac",
            "MTGRASTORE":"b8ca3a65-01f1-11e4-fbb5-648e95bbb126",
            "PENRISTORE":"02918194-9af1-11ec-e98e-4d79094c68c7",
            "SANDSTORE":"0a78fa61-53f1-11e6-fc70-27e0dfbe10ac",
            "TOOWOSTORE":"06bf537b-c7f1-11e6-f6b9-84a3ff4678b1",
            "TOWNSSTORE": "02918194-9af1-11ec-f391-ca9301f0ad5a",
            "WESLYSTORE":"b8ca3a65-01f1-11e4-fbb5-3cd4d0a4e59f",
            "WOLLOSTORE": "06a3b11e-22f1-11f0-ecdc-7bea6b5fc4a1"
        }
        
        return branches[branch]


    def get_all_customers(self,base_url,end_point,params):
        '''Get all customers from lightspeed'''  
        response = requests.get(f"{base_url}/{end_point}", headers={"Authorization": f"Bearer {self.myob_token}"},params=params).json()
        return response

    def search_with_pagination(self, endpoint, params):
        offset = 0
        params['offset'] = offset
        all_data = []
        while True:
            #logging.info(f"Fetching next set of {params['type']} data with offset {offset}")
            response = requests.get(f"{self.myob_base_url}/{endpoint}", headers={"Authorization": f"Bearer {self.myob_token}"}, params=params).json()
            all_data.extend(response['data'])

            if not response['page_info']['has_next_page']:
                break

            offset += 1000
            params['offset'] = offset
            logging.info(f"Fetching next set of {params['type']} data with offset {offset}")

        return all_data

    def get_products(self):
        params = {'type': 'products', 'page_size': 1000}
        products = self.search_with_pagination("search", params)
        products.append({"id": "b8ca3a65-01f1-11e4-fbb5-36fabe52081c", "name": "Discount", "variant_name": "Discount", "handle": "vend-discount", "sku": "vend-discount", "supplier_code": "None", "source": "CPAP Direct", "account_code": "CPAPDIRECT", "brand": "CPAP Direct"})
        #Reduce products only to the data we need
        wanted_keys = ['id', 'name', 'variant_name', 'handle', 'sku', 'supplier_code', 'source', 'account_code', 'brand']
        #products = [{key: product[key] for key in wanted_keys} for product in products]
        return {product['id']: product for product in products}
    
    
    def get_products_by_sku(self):
        params = {'type': 'products', 'page_size': 1000}
        products = self.search_with_pagination("search", params)
        products.append({"id": "b8ca3a65-01f1-11e4-fbb5-36fabe52081c", "name": "Discount", "variant_name": "Discount", "handle": "vend-discount", "sku": "vend-discount", "supplier_code": "None", "source": "CPAP Direct", "account_code": "CPAPDIRECT", "brand": "CPAP Direct"})
        #Reduce products only to the data we need
        wanted_keys = ['id', 'name', 'variant_name', 'handle', 'sku', 'supplier_code', 'source', 'account_code', 'brand']
        #products = [{key: product[key] for key in wanted_keys} for product in products]
        
        return_data = {product['sku']: product for product in products}
        #return_data["airmini connector ac1"] = return_data["AIRMINI_CONNECTOR_AC1"]
        return return_data

    def get_kit_component_ids(self, id):
        product_ids = requests.get(f"https://cpapdirect.retail.lightspeed.app/api/3.0/products/{id}", headers={"Authorization": f"Bearer {self.myob_token}"}).json()['data']['composite_bom']
        return product_ids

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
    
    def get_sales_by_refnumbers(self, receipts):
        sales = []
        for receipt in receipts:
            params = {'type': 'sales', 'invoice_number': receipt}
            numbers = self.search_with_pagination("search", params)
            sales.extend(numbers)
        
        return sales
    
    def get_on_account_sales_old_endpoint(self, date_from):
        
        sales = []

        #On Account
        response = requests.get(f"https://cpapdirect.retail.lightspeed.app/api/register_sales?since={date_from}T14:00:00Z&status=ONACCOUNT", headers={"Authorization": f"Bearer {self.token}"}).json()['register_sales']
        sales.extend(response)
        #On Account Closed
        response = requests.get(f"https://cpapdirect.retail.lightspeed.app/api/register_sales?since={date_from}T14:00:00Z&status=ONACCOUNT_CLOSED", headers={"Authorization": f"Bearer {self.token}"}).json()['register_sales']
        sales.extend(response)
        
        return sales
    
    def get_shopify_sales(self, date_from, date_to, override_id = ''):
        logging.info("Starting Shopify Sale Payment Fetch")
        sales = []
        if override_id != '':
            #For Testing specific sales
            params = {'type': 'sales', '_id': override_id}
            sales = self.search_with_pagination("search", params)
        else:
            #Old Register - Kept in as request from Jade
            params = {'type': 'sales', 'date_from': f'{date_from}T14:00:00Z', 'date_to': f'{date_to}T14:00:00Z', 'page_size': 1000, 'outlet_id': 'dc85058a-a6f1-11e5-e112-310bd7c44ef6'}
            sales = self.search_with_pagination("search", params)
            
            #New Register as of 2/12/2024
            params = {'type': 'sales', 'date_from': f'{date_from}T14:00:00Z', 'date_to': f'{date_to}T14:00:00Z', 'page_size': 1000, 'outlet_id': '0af7b240-abf1-11e8-eddc-68a94cb1cd2f'}
            new_outlet_sales = self.search_with_pagination("search", params)
            
            sales.extend(new_outlet_sales)

        #Filter out sales that are not SHOPIFY
        shopfiy_sales = [sale for sale in sales if sale['source'] == 'SHOPIFY']
        return shopfiy_sales
    
    def search(self, endpoint, params):
        response = requests.get(f"{self.myob_base_url}/{endpoint}", headers={"Authorization": f"Bearer {self.myob_token}"}, params=params).json()
        return response['data']

    def get_registers(self):
        registers = self.search("registers", {})
        return {register['id']: register for register in registers}
    
    def get_customer_by_id(self, customer_id):
        url = f"{self.myob_base_url}/customers/{customer_id}"
        response = requests.get(url, headers={"Authorization": f"Bearer {self.myob_token}"})
        return response.json()

    async def get_customer(self, session, customer_id):
        url = f"{self.myob_base_url}/customers/{customer_id}"
        async with session.get(url, headers={"Authorization": f"Bearer {self.myob_token}"}) as response:
            return await response.json()

    async def _get_customers_from_sales_async(self, sales):
        async with aiohttp.ClientSession(headers={"Authorization": f"Bearer {self.myob_token}"}) as session:
            tasks = [self.get_customer(session, sale['customer_id']) for sale in sales]
            customers = await asyncio.gather(*tasks) 
            return {customer['data']['id']: customer['data'] for customer in customers}

    def get_customers_from_sales(self, sales):
        return asyncio.run(self._get_customers_from_sales_async(sales))
    
    def get_customer_groups(self):
        groups = self.search("customer_groups", {})
        return groups
    
    def get_branch(self, sale, registers, customer=None):
        
        if customer:
            if '06a3b11e-22f1-11f0-eacd-31f574646e14' in customer['customer_group_ids']:
                return "ASTA"
        
        branches = [
        {"code": "DVET", "name": "DVA"},
        {"code": "ACAN", "name": "Canberra"},
        {"code": "ONLI", "name": ""},
        {"code": "ONLI", "name": "Online Store"},
        {"code": "NGOS","name": "Gosford"},
        {"code": "NMAS","name": "Mascot"},
        {"code": "NPEN","name": "Penrith"},
        {"code": "QBIL","name": "Biloela"},
        {"code": "QCHE","name": "Chermside"},
        {"code": "QGLA","name": "Gladstone"},
        {"code": "QGOL","name": "Gold Coast"},
        {"code": "QIPS","name": "Ipswich"},
        {"code": "QMAC","name": "Mackay"},
        {"code": "QMAR","name": "Maroochydore"},
        {"code": "QMBH","name": "Maryborough"},
        {"code": "QMOR","name": "Morayfield"},
        {"code": "QMTG","name": "Mt Gravatt"},
        {"code": "QMTG","name": "Main"},
        {"code": "QSAN","name": "Sandstone Point"},
        {"code": "QTOO","name": "Toowoomba"},
        {"code": "QTOW","name": "Townsville"},
        {"code": "QTWG", "name": "Wesley"},
        {"code": "SADE","name": "Adelaide"},
        {"code": "VBAL","name": "Ballarat"},
        {"code": "VBEN","name": "Bendigo"},
        {"code": "QTWG", "name": "The Wesley Hospital"},
        {"code": "QGOL", "name": "Online Store Gold Coast"},
        {"code": "QCAI", "name": "Cairns 1"},
        {"code": "QHER", "name": "Hervey Bay"},
        {"code": "VGEE", "name": "Geelong"},
        {"code": "NWOL", "name": "Wollongong"},
        ]
        
        if sale['register_id'] not in registers:
            register =  self.search(f"registers/{sale['register_id']}", {})
            registers[sale['register_id']] = register['data']['name'].rstrip()
        #print(sale['register_id'], register_ids)
        try:
            myob_branch = next(filter(lambda x: x['name'].strip() == registers[sale['register_id']]['name'].strip(), branches))['code']
            return myob_branch
        except:
            logging.error(f"Error getting branch for sale {sale['id']} - Register {sale['register_id']}")

    def check_and_add_new_customer_to_asta_group(self, customer, sale, asta_group):
        """
        Check if a customer is new (created within a day of the sale) and add them to ASTA customer group if they are.
        
        Args:
            customer (dict): Customer data from Lightspeed
            sale (dict): Sale data from Lightspeed
            
        Returns:
            bool: True if customer was added to ASTA group, False otherwise
        """
        try:
            # Parse the dates
            customer_created_at = datetime.fromisoformat(customer['created_at'].replace('Z', '+00:00'))
            sale_created_at = datetime.fromisoformat(sale['created_at'].replace('Z', '+00:00'))
            
            # Calculate the time difference
            time_difference = abs((customer_created_at - sale_created_at).total_seconds())
            one_day_in_seconds = 24 * 60 * 60  # 24 hours in seconds
            
            # If customer was created within a day of the sale, they're likely a new customer
            if time_difference <= one_day_in_seconds:
                logging.info(f"Customer {customer['id']} appears to be new (created within a day of sale)")
                
                
                
                
                    
                    # Update customer to add them to the ASTA group
                    # Note: This assumes the customer_group_id field can be updated
                    # You may need to adjust the field name based on Lightspeed API documentation
                update_data = {
                    'customer_group_id': asta_group
                }
                
                response = self.update_customer(customer['id'], update_data)
                if response.status_code == 200:
                    logging.info(f"Successfully added customer {customer['id']} to ASTA group")
                    return True
                else:
                    logging.error(f"Failed to add customer to ASTA group: {response.status_code} - {response.text}")
                    return False
           
            else:
                logging.info(f"Customer {customer['id']} is not new (created {time_difference/3600:.1f} hours from sale)")
                return False
                
        except Exception as e:
            logging.error(f"Error checking/adding customer to ASTA group: {e}")
            return False