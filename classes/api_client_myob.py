import datetime
import json
import requests
import logging

import urllib
from classes.config.myob_config import MYOBConfig
from utils.logging import LoggingSetup
from utils.decorator import retry_on_exception

class MYOBAPI:
    def __init__(self, config: MYOBConfig):
        self.session = requests.Session()
        self.username = config.myob_username
        self.password = config.myob_password
        self.tenant = config.myob_tenant
        self.base_url = "https://cpap.myobadvanced.com/entity/auth"

        self.myob_product_cache = {
            "ayolite-light-therapy-glasses": "AYOLITE",
            "630020-kit": "630020",
            "630019-kit": "630019",
            "630021-kit": "630021",
            "philips-wisp-headgear": "1094082",
            "nto-HSDM": "HSDM",
            "NTO-37297": "37297",
            "fisher--paykel-hc385-chamber": "HC385S",
            "smartmed-idisc-/-ibreeze-dc-converter": "I36013",
            "1090478": "1094078",
            "CUSTOM": "MISCELLANEOUS-ITEM",
            "CANBERRA": "MISCELLANEOUSITEM",
            "HERVEYBAY": "MISCELLANEOUSITEM",
            "Bendigo": "MISCELLANEOUSITEM",
            "pricebeat": "MISCELLANEOUSITEM",
            "12550-claim": "MBS12250.MF",
            "seatec-sleeptight-chin-and-mouth-strap": "CHIN4",
            "seatec-sleeptight-chin-and-mouth-strap1": "CHIN6",
            "seatec-sleeptight-chin-and-mouth-strap2": "CHIN5",
            "black-friday-cashback-2024": "MISCELLANEOUSITEM",
            "hushd-avera": "HSD-AVR-TMP",
            "Canberra": "MISCELLANEOUSITEM",
            "MarselloDiscount": "MISCELLANEOUSITEM",
            "HerveyBay": "MISCELLANEOUSITEM",
            "Wollongong": "MISCELLANEOUSITEM",
            
        }
        
        self.ignored_inventory_ids = [
            "AYB-LARGE-BAGS-50-PACK---11347",
            "HC360",
            "AC CREAM-ATR",
            "LB3600-24",
            "K625LS-14",
            "LB3600-12",
            "J740L-14",
            "EMETERMEXPLORE/SAGEGREEN",
            "1035717",
            "K625LS-12",
            "1035708",
            "AIRMINI-ADAPTER-FOR-OZONE-CLEA",
            "AIRMINI-TUBING-38822",
            "ATF20SKL",
            "ATF20SKM",
            "LB3600-16",
            "LVL3-HSAT-GEN",
            "1094060",
            "1144267",
            "IBR25STA",
            "J740L-16",
            "J740L-10",
            "K625LS-20",
            "LB3600-8",
            "MYAIRVO-CONSUMABLES-2-MONTH-ME",
            "NTS SMEDS-05",
            "P106LS-10",
            "SMARTMEDRESCOMFXD200",
            "P24R09PLK",
            "37436",
            "39105",
            "IPOWER-BATTERY-I36010",
            "J740L-8",
            "LB3600-10",
            "RESMED-OXIMETRY-MODULE---HIRE",
            "SMARTMEDRESCOMFXD200",
            "LVL3-HSAT-LOCKIE",
            "1105161",
            "1125035",
            "1035708",
            "P106LS-16",
            "LB3600-22",
            "K625LS-20",
            "P106MS-S",
            "J740M-M",
            "P106MS-4XL",
            "P106MS-XL",
            "J740L-24",
            "J740L-22",
            "J740L-20",
            "J740L-18",
            "P106LS-18",
            "P106LS-26",
            "K625LS-22",
            "K625LS-8",
            "FREIGHTINCOMING",
            "TRIAL-PAP",
            "MASKTRIAL-PAP",
            "PHONE-PAP",
            "AUSPOSTINTERNATIONAL",
            "LVL2DEVICE-1MO-NX",
            "K625LS-10",
            "J740M-L",
            "J740L-12",
            "AUSTRALIA-POST-STANDARD-SHIPPI",
            "BHC-SL690035-02",
            "BHC-SL690035-03",
            "BHC-SOW080-1",
            "BHC-TOE001-1",
            "CPAPDECORATIVEPURPLESTAIN",
            "CPAP-DECORATIVE-SKIN-DESIGN---",
            "CPAPDECORATIVEVINTAGE",
            "CPAPDECORATIVEVINTAGEGARDEN",
            "CPAPDECORATIVEVINTAGEREDFLO",
            "CPAPDECORATIVEWATERCOLOURFER",
            "IBR20CHT",
            "IBRFIL6",
            "IDSC20A",
            "J740M-3XL",
            "J740M-M",
            "J740M-S",
            "J740M-XL",
            "K625LS-16",
            "K625LS-18",
            "K625LS-24",
            "LB3600-14",
            "LB3600-22",
            "P106LS-12",
            "P106LS-14",
            "P106LS-24",
            "P106LS-8",
            "P106MS-S",
            "PATIENTNOTES",
            "RESMEDAIRMINIP10SETUPKIT",
            "SH112-5XL",
            "SH112-L",
            "SH112-M",
            "SH112-S",
            "SH113-2XL",
            "SH113-4XL",
            "SH113-5XL",
            "SH113-L",
            "SH113-M",
            "SH113-S",
            "SH113-XL",
            "THC-NX513010-USED",
            "P106MS-M",
            "37461",
        ]


    def login(self, tenant=None):
        login = self.session.post(f"{self.base_url}/login", json={
            "name": self.username,
            "password": self.password,
            "company": self.tenant,
            "branch": "HEAD"
        },timeout=180)
        if login.status_code == 204:
            logging.info("Logged into MYOB")
        else:
            logging.error(f"Error logging into MYOB: {login.status_code} {login.text}")
            exit(1)

    def logout(self):
        logging.info("Logging out of MYOB")
        self.session.post(f"{self.base_url}/logout", cookies=self.session.cookies)
        
    def update_shipment_note(self, id, note):
        response = self.session.put(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Shipment",headers={"If-Match": "*"} ,json={"id": id, "note": {"value": note}})
        return response
        
    def update_purchase_receipt_note(self, id, note):
        response = self.session.put(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/PurchaseReceipt",headers={"If-Match": "*"} ,json={"id": id, "note": {"value": note}})
        return response

    def update_adjustment_note(self, id, note):
        response = self.session.put(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/InventoryAdjustment",headers={"If-Match": "*"} ,json={"id": id, "note": {"value": note}})
        return response
    
    def update_transfer_note(self, id, note):
        response = self.session.put(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/TransferOrder",headers={"If-Match": "*"} ,json={"id": id, "note": {"value": note}})
        return response
        
    def get_supplier_by_id(self, supplier_id):
        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Vendor?$filter=VendorID eq '{supplier_id}'", timeout=180)
        return response.json()
        
    def get_patient_note_guids(self, customer_guid):
        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Activity?$filter=RelatedEntityNoteID eq guid'{customer_guid}'")
        
        return [x['note']['value'] for x in response.json() if x]
        
    @retry_on_exception(max_retries=3, wait_time=3, exceptions=(requests.exceptions.JSONDecodeError, requests.exceptions.RequestException))         
    def create_patient_note(self, customer_guid, myob_customer_id, sale):
        
        payload = {
            "note": {"value": sale['id']},
            "Body": {"value": sale['note']},
            "Summary": {"value": "Patient Notes"},
            "Date": {"value": sale['created_at']},
            "RelatedEntityNoteID": {"value": customer_guid},
            "RelatedEntityType": {"value": "Customer"},
            "RelatedEntitiyDescriptiopn": {"value": myob_customer_id},
            "Status": {"value": "Completed"},
            "Type": {"value": "N"}
        }
        #logging.info(f"Creating patient note for sale {sale['id']} - json: {json.dumps(payload)}")
        response = self.session.put(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Activity", json=payload,timeout=180)
        
        return response
        

    @retry_on_exception(max_retries=3, wait_time=3, exceptions=(requests.exceptions.JSONDecodeError, requests.exceptions.RequestException))
    def release_invoice(self, guid):
        response = self.session.post(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice/ReleaseSalesInvoice", json={"entity": {"id": guid}},timeout=180)
        if response.status_code == 202 or response.status_code == 200 or response.status_code == 204:
            logging.info(f"{response.headers['Location']} - Released invoice")
            
            logging.info(f"Released invoice")
            return True
        else:

            logging.error(f"Error releasing invoice: {response.status_code} {response.json()}")
            response.raise_for_status()
            return False

    def prepare_sales_invoice(self, guid):
        response = self.session.post(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesOrder/PrepareSalesInvoice", json={"entity": {"id": guid}})
        if response.status_code == 202 or response.status_code == 200 or response.status_code == 204:
            logging.info(f"Prepared Sales Invoice")
            return True
        else:
            logging.error(f"Error releasing invoice: {response.status_code} {response.json()}")

            return False

    @retry_on_exception(max_retries=3, wait_time=3, exceptions=(requests.exceptions.JSONDecodeError, requests.exceptions.RequestException))
    def post_invoice(self, payload, sale):
        #logging.info(f"Posting invoice for sale {sale['id']} - json: {json.dumps(payload)}")
        response = self.session.put("https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice", json=payload, timeout=180)
        if response.status_code == 200:
            logging.info(f"Created invoice {response.json()['ReferenceNbr']['value']}")
            # Check invoice total from lightspeed = what was returned from myob
            # If sale type is credit memo, check abs total
            if payload['Type']['value'] == "Credit Memo":
                if abs(response.json()['Amount']['value']) != abs(sale['total_price_incl']):
                    logging.warning(f"Error Invoice price mismatch {response.json()['ReferenceNbr']['value']}, invoice total {response.json()['Amount']['value']} does not match sale total {sale['total_price_incl']}")

                    # if within 1 cent, continue
                    print(abs(abs(response.json()['Amount']['value']) - abs(sale['total_price_incl'])))
                    if abs(abs(response.json()['Amount']['value']) - abs(sale['total_price_incl'])) < 0.1:
                        logging.info(f"Sale {sale['id']} and invoice {response.json()['ReferenceNbr']['value']} are within 1 cent, continuing")
                        return response.json()['ReferenceNbr']['value'], response.json()["id"]
                    else: 
                        logging.error(f"Sale {sale['id']} and invoice {response.json()['ReferenceNbr']['value']} are not within 1 cent, returning None")

                    return None, None
            else:
                # pass
                if response.json()['Amount']['value'] != sale['total_price_incl']:
                    logging.warning(f"Error Invoice price mismatch {response.json()['ReferenceNbr']['value']}, invoice total {response.json()['Amount']['value']} does not match sale total {sale['total_price_incl']}")
                    # return response.json()['ReferenceNbr']['value'], response.json()["id"]
                    print(abs(abs(response.json()['Amount']['value']) - abs(sale['total_price_incl'])))
                    if abs(abs(response.json()['Amount']['value']) - abs(sale['total_price_incl'])) < 0.1:
                        logging.info(f"Sale {sale['id']} and invoice {response.json()['ReferenceNbr']['value']} are within 1 cent, continuing")
                        return response.json()['ReferenceNbr']['value'], response.json()["id"]
                    else:
                        logging.error(f"Sale {sale['id']} and invoice {response.json()['ReferenceNbr']['value']} are not within 1 cent, returning None")
                    return None, None

            return response.json()['ReferenceNbr']['value'], response.json()["id"]

        # Server Error - MYOB, not much we can do :(
        elif response.status_code == 500:
            logging.warning(f"Error posting invoice: {response.status_code} {response.json()}")
            response.raise_for_status()

            return None, None

        # Most likely we did something wrong or shit hit the fan
        else:
            logging.error(f"Error posting invoice: {response.status_code} - {response.json()}")
            return None, None

    def post_shopify_invoice(self, payload, sale):
        response = self.session.put("https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesOrder", json=payload)
        if response.status_code == 200:
            logging.info(f"Created invoice {response.json()['OrderNbr']['value']}")
            # Check invoice total from lightspeed = what was returned from myob
            # if response.json()['Amount']['value'] != sale['total_price']:
            #     logging.error(f"Error Invoice price mismatch {response.json()['OrderNbr']['value']}, invoice total {response.json()['Amount']['value']} does not match sale total {sale['total_price']}")
            #     #return response.json()['ReferenceNbr']['value'], response.json()["id"]
            #     return None, None

            return response.json()['OrderNbr']['value'], response.json()["id"]

        else:
            logging.error(f"Error posting invoice: {response.status_code} {response.json()}")
            return None, None
        
        
    def get_myob_lightspeed_payments(self, date_from, date_to):
        date_from_format = urllib.parse.quote_plus(f"{date_from}T00:00:00+00:00")
        date_to_format = urllib.parse.quote_plus(f"{date_to}T00:00:00+00:00")
        #response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment?$filter=Status eq 'Closed' and Description ne '2Gen Robot' and CustomerID ne '1000555' and Type eq 'Payment'").json()

        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment?$filter=ApplicationDate ge datetimeoffset'{date_from_format}' and ApplicationDate le datetimeoffset'{date_to_format}' and Status eq 'Closed' and Description ne '2Gen Robot' and CustomerID ne '1000555' and Type eq 'Payment'").json()
        #response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment?$filter=AccountRef eq '{customer['customer_code']}'", timeout=180)
        return response
        
    def get_myob_purchase_receipts(self, date_from, date_to):
        date_from_format = urllib.parse.quote_plus(f"{date_from}T00:00:00+00:00")
        date_to_format = urllib.parse.quote_plus(f"{date_to}T00:00:00+00:00")

        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/PurchaseReceipt?$filter=Date ge datetimeoffset'{date_from_format}' and Date le datetimeoffset'{date_to_format}'&$expand=Details").json()
        #response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment?$filter=AccountRef eq '{customer['customer_code']}'", timeout=180)
        return response

    def get_myob_shipments(self, date_from, date_to):
        date_from_format = urllib.parse.quote_plus(f"{date_from}T00:00:00+00:00")
        date_to_format = urllib.parse.quote_plus(f"{date_to}T00:00:00+00:00")

        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Shipment?$filter=Status eq 'Completed' and ShipmentDate ge datetimeoffset'{date_from_format}' and ShipmentDate le datetimeoffset'{date_to_format}'&$expand=Details").json()
        #response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment?$filter=AccountRef eq '{customer['customer_code']}'", timeout=180)
        return response

    def get_myob_inventory_adjustments(self, date_from, date_to):
        date_from_format = urllib.parse.quote_plus(f"{date_from}T00:00:00+00:00")
        date_to_format = urllib.parse.quote_plus(f"{date_to}T00:00:00+00:00")

        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/InventoryAdjustment?$filter=Status eq 'Released' and Date ge datetimeoffset'{date_from_format}' and Date le datetimeoffset'{date_to_format}'&$expand=Details").json()
        #response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment?$filter=AccountRef eq '{customer['customer_code']}'", timeout=180)
        return response

    def get_myob_onestep_transfers(self, date_from, date_to):
        date_from_format = urllib.parse.quote_plus(f"{date_from}T00:00:00+00:00")
        date_to_format = urllib.parse.quote_plus(f"{date_to}T00:00:00+00:00")

        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/TransferOrder?$filter=TransferType eq '1-Step' and Date ge datetimeoffset'{date_from_format}' and Date le datetimeoffset'{date_to_format}'&$expand=Details").json()
        #response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment?$filter=AccountRef eq '{customer['customer_code']}'", timeout=180)
        return response

    def get_customer_id(self, customer):
        """
        Try to find the customer by AccountRef exactly first,
        then retry after stripping spaces (and zero-width spaces).
        Returns (CustomerID, id) or (None, None).
        """
        base_url = "https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Customer"

        # Normalise the incoming code (remove stray zero-width spaces, trim)
        raw = customer.get('customer_code')
        raw = raw.replace("\\u200b", "").replace("\u200b", "")

        # Build attempt list: exact first, then no-spaces
        attempts = [
            raw,
            raw.replace(" ", ""),
        ]

        for idx, code in enumerate(attempts):
            # Escape single quotes for OData literal strings
            odata_literal = code.replace("'", "''")
            odata_filter = f"AccountRef eq '{odata_literal}'"

            try:
                resp = self.session.get(base_url, params={"$filter": odata_filter}, timeout=180)
            except Exception as e:
                logging.error(f"Error calling Customer endpoint: {e}")
                return None, None

            if resp.status_code != 200:
                # If the API itself errored, bail out (don’t bother the second attempt on server errors)
                logging.error(f"Error getting customer id: {resp.status_code} {resp.text}")
                return None, None

            # Parse JSON safely
            try:
                data = resp.json()
            except ValueError:
                logging.error("Customer lookup returned non-JSON response.")
                return None, None

            if data:
                try:
                    customer_id = data[0]["CustomerID"]["value"]
                    internal_id = data[0]["id"]
                    which = "no-space fallback" if idx == 1 else "exact match"
                    logging.info(
                        f"Found customer {customer_id} - {customer.get('customer_code')} ({which})"
                    )
                    return customer_id, internal_id
                except Exception:
                    logging.error("Response JSON didn't have expected keys; returning None, None")
                    return None, None

        # Nothing found on either attempt
        return None, None

    def create_customer(self, customer, customer_groups):
        states = {
            "Queensland": "QLD",
            "New South Wales": "NSW",
            "Western Australia": "WA",
            "Victoria": "VIC",
            "Northern Territory": "NT",
            "South Australia": "SA",
            "Australian Capital Territory": "ACT",
            "Tasmania": "TAS",
            "TASMANIA": "TAS"
        }

        price_classes = {
            "BADAC": "BADAC",
            "BHS": "BHS",
            "Carbal": "CARBAL",
            "CentrePay": "CENTREPAY",
            "COOP Study": "COOP STUDY",
            "CWAATSICH": "CWAATSICH",
            "Deceased": "DECEASED",
            "Dr Ashleigh Cruickshaw": "DR CRUICKS",
            "Dr Dalgleish": 9,
            "Dr Das": "DR DAS",
            "Dr Deller": "DR DELLER",
            "Dr Feenstra": "DR FEENSTR",
            "Dr Garg": "DR GARG",
            "Dr Gleeson": "DR GLEESON",
            "Dr Heiner": "DR HEINER",
            "Dr Karmakar": "DR KARMAKA",
            "Dr Lee": "DR LEE",
            "Dr Lockie": "DR LOCKIE",
            "Dr Rafter": "DR RAFTER",
            "Dr Sheehy": "DR SHEEHY",
            "Dr Simon Slader": "DR SIMON S",
            "Dr Siriwardana": "DR SIRIWAR",
            "Dr Thompson": "DR THOMPSO",
            "Dr Tolhurst": "DR TOLHURS",
            "Dr Varga": "DOR VARGA",
            "Dr. Dalgleish STA": 26,
            "Dr. Kwong": "DR KWONG",
            "Dr. Tran": "DR TRAN",
            "DVA": "DVA",
            "Gold Coast": "GOLD COAST",
            "Gosford": "GOSFORD",
            "HCP": "HCP",
            "IUIH": "IUIH",
            "Lullaby": "LULLUBY",
            "MANSE": "MANSE",
            "Maroochydore": "MAROOCHYDO",
            "Moranbah": "MORANBAH",
            "NDIS": "NDIS",
            "NDIS-LCH": "NDIS LCH",
            "QLD Health and Public Trust": "QLD HEALTH",
            "Rise Pt": "RISE",
            "Sandstone Point": "SANDSTONE",
            "Sleep Dynamics": "SLEEP DYNA",
            "Sleep Testing Australia": "STA",
            "STA DVA": "STA DVA",
            "STA HCP": "STA HCP",
            "STA NDIS": "STA NDIS",
            "STA Sandstone Point": "STA SANDST",
            "Subscription": "SUBSCRIPTI",
            "Test pricebook": "TEST PRICE",
            "UFS": "UFS",
            "VBA": "VBA",
            "W/S 45 / 40 / 35": "WS45 40 35",
            "W/S 50/50/40": "WS50 50 40",
            "W/S Amcal Group": "WS AMCAL G",
            "W/S UPL": "WS UPL",
            "WS CPAP Sleep Care": "WS CPAP SC",
            "WS LL": "WS LL",
            "WS SLA": "WS SLA",
            "WS The CPAP Shop": "WS THECPAP",
            "All Customers": "ALL CUSTOM"
        }

        # customer_group = next(filter(lambda x: x['id'] == customer['customer_group_id'], customer_groups), None)
        # customer_group_id = customer_group.get("name", None)
        # price_class_id = price_classes.get(customer_group_id, "ALL CUSTOM")
        price_class_id = "ALL CUSTOM"
        post = None

        if not customer['physical_country_id']:
            customer['physical_country_id'] = "AU"

        if customer['physical_city']:
            city = customer['physical_city']
        else:
            city = customer['physical_suburb']

        if customer['physical_postcode']:
            post = customer['physical_postcode']
        else:
            post = customer['postal_postcode']

        # Postcode fix
        if post != None:
            if post and len(post) != 4 or not post.isnumeric():
                post = None

        if customer['physical_state']:
            try:
                state = states[customer['physical_state']]
            except:
                state = customer['physical_state']
        elif customer['postal_state']:
            try:
                state = states[customer['postal_state']]
            except:
                state = customer['postal_state']
        else:
            state = None

        if customer['first_name'] == None:
            customer['first_name'] = ""
        if customer['last_name'] == None:
            customer['last_name'] = ""

        #!Important Duplicate the mobile and phone if one either is missing
        if customer['mobile'] and not customer['phone']:
            customer['phone'] = customer['mobile']

        if customer['phone'] and not customer['mobile']:
            customer['mobile'] = customer['phone']

        myob_payload = {
            "AccountRef": {"value": customer['customer_code'].replace(' ', '')},
            "VendRef": {"value": customer['customer_code'].replace(' ', '')},
            #"dob": dob,
            "Attributes": [
                 
            ],

            "AddressCity": {
                "value": city
            },
            "AddressCountry": {
                "value": customer['physical_country_id']
            },
            "AddressLine1": {
                "value": customer['physical_address_1']
            },
            "AddressLine2": {
                "value": customer['physical_address_2']
            },
            "AddressState": {
                "value": state
            },
            "AddressPostCode": {"value": post},
            "CurrencyID": {
                "value": "AUD"
            },
            "CurrencyRateType": {
                "value": "SPOT"
            },
            "CustomerClass": {
                "value": "CUSTDFT"
            },
            "CustomerID": {
                "value": "<NEW>"
            },
            "CustomerName": {
                "value": customer['first_name'].capitalize() + ' ' + customer['last_name'].capitalize()
            },
            "EnableCurrencyOverride": {
                "value": True
            },
            "EnableRateOverride": {
                "value": True
            },
            "EnableWriteOffs": {
                "value": True
            },
            "Email": {
                "value": customer['email']
            },
    
            "LocationName": {
                "value": "Primary Location"
            },
            "MultiCurrencyStatements": {
                "value": False
            },
            "OrderPriority": {
                "value": 0
            },
            "ParentRecord": {},
            "Cell": { "value": customer['mobile']},
            "CellType": {
                "value": "Cell"
            },
            "Phone": { "value": customer['phone']},
            "PhoneType": { "value": "Home"},
            "PriceClassID": {"value": price_class_id},
            "PrintInvoices": {
                "value": False
            },
            "PrintStatements": {
                "value": False
            },
            "ResidentialDelivery": {
                "value": False
            },
            "SaturdayDelivery": {
                "value": False
            },
            "SendInvoicesbyEmail": {
                "value": False
            },
            "SendStatementsbyEmail": {
                "value": False
            },
            "ShippingAddressOverride": {},
            "ShippingBranch": {},
            "ShippingContactOverride": {},
            "ShippingRule": {
                "value": "Back Order Allowed"
            },
            "ShippingTerms": {},
            "ShippingZoneID": {},
            "ShipVia": {
                "value": "LOCAL"
            },
            "StatementCycleID": {
                "value": "EOTM"
            },
            "StatementType": {
                "value": "Open Item"
            },
            "Status": {
                "value": "Active"
            },
            "TaxRegistrationID": {},
            "TaxZone": {
                "value": "DOMESTIC"
            },
            "Terms": {
                "value": "CASHONLY"
            },
            "WarehouseID": {},
            "WriteOffLimit": {
                "value": 1.0000
            },
            "custom": {}
        }

        if customer['date_of_birth']:
            myob_payload['Attributes'].append(
                {
                    "AttributeID": {
                        "value": "DOB"
                    },
                    "Value": {
                        "value": f"{customer['date_of_birth']} 00:00:00.000"
                    }
                }
            )

        if customer['gender']:
            myob_payload['Attributes'].append(
                  {
                "AttributeID": {
                    "value": "GENDER"
                },
                        "Value": {
                    "value": customer['gender']
                }
            }
            )

        response = self.session.put("https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Customer", json=myob_payload, timeout=180)
        if response.status_code == 201 or response.status_code == 200:
            logging.info(f"Created customer {customer['customer_code']} - {response.json()['CustomerID']['value']}")
            return response.json()['CustomerID']['value'], response.json()['id']
        else:
            # Wrap posting to myob with the logging and errors? DRY?
            if 'error' in response.json() and 'state cannot be found in the system' in response.json()['error']:
                myob_payload["AddressState"]['value'] = None
                response = self.session.put("https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Customer", json=myob_payload)
                if response.status_code == 201 or response.status_code == 200:
                    logging.info(f"Created customer {customer['customer_code']} - {response.json()['CustomerID']['value']}")
                    return response.json()['CustomerID']['value'], response.json()['id']
                else:
                    logging.error(f"Error creating customer: {response.status_code} {json.dumps(response.json())}")
                    return None, None
           

            logging.error(f"Error creating customer: {response.status_code} {json.dumps(response.json())}")
            return None, None
    
    def update_customer(self, customer, myob_customer_id, ref_number):
        states = {
            "Queensland": "QLD",
            "New South Wales": "NSW",
            "Western Australia": "WA",
            "Victoria": "VIC",
            "Northern Territory": "NT",
            "South Australia": "SA",
            "Australian Capital Territory": "ACT",
            "Tasmania": "TAS",
            "TASMANIA": "TAS"
        }

        price_classes = {
            "BADAC": "BADAC",
            "BHS": "BHS",
            "Carbal": "CARBAL",
            "CentrePay": "CENTREPAY",
            "COOP Study": "COOP STUDY",
            "CWAATSICH": "CWAATSICH",
            "Deceased": "DECEASED",
            "Dr Ashleigh Cruickshaw": "DR CRUICKS",
            "Dr Dalgleish": 9,
            "Dr Das": "DR DAS",
            "Dr Deller": "DR DELLER",
            "Dr Feenstra": "DR FEENSTR",
            "Dr Garg": "DR GARG",
            "Dr Gleeson": "DR GLEESON",
            "Dr Heiner": "DR HEINER",
            "Dr Karmakar": "DR KARMAKA",
            "Dr Lee": "DR LEE",
            "Dr Lockie": "DR LOCKIE",
            "Dr Rafter": "DR RAFTER",
            "Dr Sheehy": "DR SHEEHY",
            "Dr Simon Slader": "DR SIMON S",
            "Dr Siriwardana": "DR SIRIWAR",
            "Dr Thompson": "DR THOMPSO",
            "Dr Tolhurst": "DR TOLHURS",
            "Dr Varga": "DOR VARGA",
            "Dr. Dalgleish STA": 26,
            "Dr. Kwong": "DR KWONG",
            "Dr. Tran": "DR TRAN",
            "DVA": "DVA",
            "Gold Coast": "GOLD COAST",
            "Gosford": "GOSFORD",
            "HCP": "HCP",
            "IUIH": "IUIH",
            "Lullaby": "LULLUBY",
            "MANSE": "MANSE",
            "Maroochydore": "MAROOCHYDO",
            "Moranbah": "MORANBAH",
            "NDIS": "NDIS",
            "NDIS-LCH": "NDIS LCH",
            "QLD Health and Public Trust": "QLD HEALTH",
            "Rise Pt": "RISE",
            "Sandstone Point": "SANDSTONE",
            "Sleep Dynamics": "SLEEP DYNA",
            "Sleep Testing Australia": "STA",
            "STA DVA": "STA DVA",
            "STA HCP": "STA HCP",
            "STA NDIS": "STA NDIS",
            "STA Sandstone Point": "STA SANDST",
            "Subscription": "SUBSCRIPTI",
            "Test pricebook": "TEST PRICE",
            "UFS": "UFS",
            "VBA": "VBA",
            "W/S 45 / 40 / 35": "WS45 40 35",
            "W/S 50/50/40": "WS50 50 40",
            "W/S Amcal Group": "WS AMCAL G",
            "W/S UPL": "WS UPL",
            "WS CPAP Sleep Care": "WS CPAP SC",
            "WS LL": "WS LL",
            "WS SLA": "WS SLA",
            "WS The CPAP Shop": "WS THECPAP",
            "All Customers": "ALL CUSTOM"
        }

        # customer_group = next(filter(lambda x: x['id'] == customer['customer_group_id'], customer_groups), None)
        # customer_group_id = customer_group.get("name", None)
        # price_class_id = price_classes.get(customer_group_id, "ALL CUSTOM")
        price_class_id = "ALL CUSTOM"
        post = None

        if not customer['physical_country_id']:
            customer['physical_country_id'] = "AU"

        if customer['physical_city']:
            city = customer['physical_city']
        else:
            city = customer['physical_suburb']

        if customer['physical_postcode']:
            post = customer['physical_postcode']
        else:
            post = customer['postal_postcode']

        # Postcode fix
        if post != None:
            if post and len(post) != 4 or not post.isnumeric():
                post = None

        if customer['physical_state']:
            try:
                state = states[customer['physical_state']]
            except:
                state = customer['physical_state']
        elif customer['postal_state']:
            try:
                state = states[customer['postal_state']]
            except:
                state = customer['postal_state']
        else:
            state = None

        if customer['first_name'] == None:
            customer['first_name'] = ""
        if customer['last_name'] == None:
            customer['last_name'] = ""

        #!Important Duplicate the mobile and phone if one either is missing
        if customer['mobile'] and not customer['phone']:
            customer['phone'] = customer['mobile']

        if customer['phone'] and not customer['mobile']:
            customer['mobile'] = customer['phone']

        myob_payload = {
            "id": myob_customer_id,
            "AccountRef": {"value": customer['customer_code']},
            "VendRef": {"value": customer['customer_code']},
            #"dob": dob,
            "Attributes": [
                 
            ],

            "AddressCity": {
                "value": city
            },
            "AddressCountry": {
                "value": customer['physical_country_id']
            },
            "AddressLine1": {
                "value": customer['physical_address_1']
            },
            "AddressLine2": {
                "value": customer['physical_address_2']
            },
            "AddressState": {
                "value": state
            },
            "AddressPostCode": {"value": post},
            "CurrencyID": {
                "value": "AUD"
            },
            "CurrencyRateType": {
                "value": "SPOT"
            },
            "CustomerClass": {
                "value": "CUSTDFT"
            },
            "CustomerID": {
                "value": ref_number
            },
            "CustomerName": {
                "value": customer['first_name'].capitalize() + ' ' + customer['last_name'].capitalize()
            },
            "EnableCurrencyOverride": {
                "value": True
            },
            "EnableRateOverride": {
                "value": True
            },
            "EnableWriteOffs": {
                "value": True
            },
            "Email": {
                "value": customer['email']
            },
    
            "LocationName": {
                "value": "Primary Location"
            },
            "MultiCurrencyStatements": {
                "value": False
            },
            "OrderPriority": {
                "value": 0
            },
            "ParentRecord": {},
            "Cell": { "value": customer['mobile']},
            "CellType": {
                "value": "Cell"
            },
            "Phone": { "value": customer['phone']},
            "PhoneType": { "value": "Home"},
            "PriceClassID": {"value": price_class_id},
            "PrintInvoices": {
                "value": False
            },
            "PrintStatements": {
                "value": False
            },
            "ResidentialDelivery": {
                "value": False
            },
            "SaturdayDelivery": {
                "value": False
            },
            "SendInvoicesbyEmail": {
                "value": False
            },
            "SendStatementsbyEmail": {
                "value": False
            },
            "ShippingAddressOverride": {},
            "ShippingBranch": {},
            "ShippingContactOverride": {},
            "ShippingRule": {
                "value": "Back Order Allowed"
            },
            "ShippingTerms": {},
            "ShippingZoneID": {},
            "ShipVia": {
                "value": "LOCAL"
            },
            "StatementCycleID": {
                "value": "EOTM"
            },
            "StatementType": {
                "value": "Open Item"
            },
            "Status": {
                "value": "Active"
            },
            "TaxRegistrationID": {},
            "TaxZone": {
                "value": "DOMESTIC"
            },
            "Terms": {
                "value": "CASHONLY"
            },
            "WarehouseID": {},
            "WriteOffLimit": {
                "value": 1.0000
            },
            "custom": {}
        }

        if customer['date_of_birth']:
            myob_payload['Attributes'].append(
                {
                    "AttributeID": {
                        "value": "DOB"
                    },
                    "Value": {
                        "value": f"{customer['date_of_birth']} 00:00:00.000"
                    }
                }
            )

        if customer['gender']:
            myob_payload['Attributes'].append(
                  {
                "AttributeID": {
                    "value": "GENDER"
                },
                        "Value": {
                    "value": customer['gender']
                }
            }
            )
        #IF Match makes it update
        response = self.session.put("https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Customer", json=myob_payload, timeout=180, headers={"If-Match": "*"})
        if response.status_code == 201 or response.status_code == 200:
            logging.info(f"Updated customer {customer['customer_code']} - {response.json()['CustomerID']['value']}")
            return response.json()['CustomerID']['value'], response.json()['id']
        else:
            # Wrap posting to myob with the logging and errors? DRY?
            if 'error' in response.json() and 'state cannot be found in the system' in response.json()['error']:
                myob_payload["AddressState"]['value'] = None
                response = self.session.put("https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Customer", json=myob_payload, headers={"If-Match": "*"})
                if response.status_code == 201 or response.status_code == 200:
                    logging.info(f"Updated customer {customer['customer_code']} - {response.json()['CustomerID']['value']}")
                    return response.json()['CustomerID']['value'], response.json()['id']
                else:
                    logging.error(f"Error Updated customer: {response.status_code} {json.dumps(response.json())}")
                    return None, None
           

            logging.error(f"Error Updated customer: {response.status_code} {json.dumps(response.json())}")
            return None, None
        
    def get_sale_by_ref_nbr(self, ref_nbr):
        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$filter=ReferenceNbr eq '{ref_nbr}'")
        if response.status_code == 200:
            return response.json()
        else:
            logging.error(f"Error getting sale by ref nbr: {response.status_code} {response.json()}")
            return None
        
    def get_ar_sale_by_ref_nbr(self, ref_nbr):
        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Invoice?$filter=ReferenceNbr eq '{ref_nbr}'")
        if response.status_code == 200:
            return response.json()
        else:
            logging.error(f"Error getting sale by ref nbr: {response.status_code} {response.json()}")
            return None
        
    def add_product_cache(self, product, myob_sku):
        self.myob_product_cache[product['sku']] = myob_sku

    def get_invoice_ids_by_date(self, date_from, date_to):
        #https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$select=VendInvoiceID&$filter=Date ge datetimeoffset'2023-11-06T00%3A00%3A00%2B10%3A00' and Date le datetimeoffset'2023-11-07T00%3A00%3A00%2B10%3A00'

        date_from_format = urllib.parse.quote_plus(f"{date_from}T00:00:00+00:00")
        date_to_format = urllib.parse.quote_plus(f"{date_to}T00:00:00+00:00")

        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$select=VendInvoiceID&$filter=Date ge datetimeoffset'{date_from_format}' and Date le datetimeoffset'{date_to_format}'")
        if response.status_code == 200:
            return [x['VendInvoiceID']['value'] for x in response.json() if x['VendInvoiceID'] and 'value' in x['VendInvoiceID']]
        else:
            logging.error(f"Error getting invoice ids: {response.status_code} {response.json()}")
            return None
        
    def get_incomplete_invoice_ids_by_date(self, date_from, date_to):
        #https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$select=VendInvoiceID&$filter=Date ge datetimeoffset'2023-11-06T00%3A00%3A00%2B10%3A00' and Date le datetimeoffset'2023-11-07T00%3A00%3A00%2B10%3A00'

        date_from_format = urllib.parse.quote_plus(f"{date_from}T00:00:00+00:00")
        date_to_format = urllib.parse.quote_plus(f"{date_to}T00:00:00+00:00")

        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$select=VendInvoiceID,ReferenceNbr,Status&$filter=Date ge datetimeoffset'{date_from_format}' and Date le datetimeoffset'{date_to_format}'")
        if response.status_code == 200:
            return_data = {}
            debug_ = response.json()
            for x in response.json():
                if x['VendInvoiceID'] and 'value' in x['VendInvoiceID'] and (x['Status']['value'] == "Open" or x['Status']['value'] == "Balanced"):
                    return_data[x["VendInvoiceID"]['value']] = x['ReferenceNbr']

            return return_data
        else:
            logging.error(f"Error getting invoice ids: {response.status_code} {response.json()}")
            return None

    def get_open_invoice_ids_by_date(self, date_from, date_to):
        #https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$select=VendInvoiceID&$filter=Date ge datetimeoffset'2023-11-06T00%3A00%3A00%2B10%3A00' and Date le datetimeoffset'2023-11-07T00%3A00%3A00%2B10%3A00'

        date_from_format = urllib.parse.quote_plus(f"{date_from}T00:00:00+00:00")
        date_to_format = urllib.parse.quote_plus(f"{date_to}T00:00:00+00:00")

        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$select=VendInvoiceID,ReferenceNbr,Status&$filter=Date ge datetimeoffset'{date_from_format}' and Date le datetimeoffset'{date_to_format}'")
        if response.status_code == 200:
            return_data = {}
            debug_ = response.json()
            for x in response.json():
                if x['VendInvoiceID'] and 'value' in x['VendInvoiceID'] and (x['Status']['value'] == "Open"):
                    return_data[x["VendInvoiceID"]['value']] = x['ReferenceNbr']

            return return_data
        else:
            logging.error(f"Error getting invoice ids: {response.status_code} {response.json()}")
            return None 

    def get_shopify_invoice_ids_by_date(self, date_from, date_to):
        #https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$select=VendInvoiceID&$filter=Date ge datetimeoffset'2023-11-06T00%3A00%3A00%2B10%3A00' and Date le datetimeoffset'2023-11-07T00%3A00%3A00%2B10%3A00'

        date_from_format = urllib.parse.quote_plus(f"{date_from}T00:00:00+00:00")
        date_to_format = urllib.parse.quote_plus(f"{date_to}T00:00:00+00:00")

        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesOrder?$select=Description&$filter=Date ge datetimeoffset'{date_from_format}' and Date le datetimeoffset'{date_to_format}'")
        if response.status_code == 200:
            debug_ = response.json()
            return [x['Description']['value'] for x in response.json() if x['Description'] and 'value' in x['Description']]
        else:
            logging.error(f"Error getting invoice ids: {response.status_code} {response.json()}")
            return None

    def get_unfulfilled_shopify_invoice_ids_by_date(self, date_from, date_to):
        #https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$select=VendInvoiceID&$filter=Date ge datetimeoffset'2023-11-06T00%3A00%3A00%2B10%3A00' and Date le datetimeoffset'2023-11-07T00%3A00%3A00%2B10%3A00'

        date_from_format = urllib.parse.quote_plus(f"{date_from}T00:00:00+00:00")
        date_to_format = urllib.parse.quote_plus(f"{date_to}T00:00:00+00:00")

        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesOrder?$select=Description,Status&$filter=Date ge datetimeoffset'{date_from_format}' and Date le datetimeoffset'{date_to_format}'")
        if response.status_code == 200:
            #Returns [{Lightspeed_GUID: Myob_ID}]
            return_data = {}
            count = 0
            debug_ = response.json()
            for x in response.json():
                if x['Description'] and 'value' in x['Description'] and x['Status']['value'] == "Open":
                    count += 1
                    return_data[x["Description"]['value']] = x['id']

            return return_data
        else:
            logging.error(f"Error getting invoice ids: {response.status_code} {response.json()}")
            return None


    def get_inventory(self, sku):

        if sku in self.myob_product_cache:
            logging.debug(f"Found SKU in cache: {sku} -> {self.myob_product_cache[sku]}")
            return self.myob_product_cache[sku]

        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/StockItem?$filter=InventoryID eq '{sku}'",timeout=180)
        if response.status_code == 200:
            try:
                logging.debug(f"Successfully got inventory id {response.json()[0]['InventoryID']['value']} for sku {sku}")
                return response.json()[0]['InventoryID']['value']
            except:

                myob_sku = self.get_non_stock_inventory(sku)
                if not myob_sku:
                    new_sku = self.convert_sku(sku)
                    if new_sku != sku:
                        # Recursion yo
                        return self.get_inventory(new_sku)
                    return None
                else:
                    return myob_sku
        else:
            logging.error(f"Error getting inventory id: {response.status_code} {response.json()}")
            return None

    def get_non_stock_inventory(self, sku):
        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/NonStockItem?$filter=InventoryID eq '{sku}'")
        if response.status_code == 200:
            try:
                # logging.info(f"Successfully got inventory id {response.json()[0]['InventoryID']['value']} for sku {sku}")
                return response.json()[0]['InventoryID']['value']
            except:

                new_sku = self.convert_sku(sku)
                if new_sku != sku:
                    # Recursion yo
                    return self.get_non_stock_inventory(new_sku)
                return None
        else:
            logging.error(f"Error getting inventory id: {response.status_code} {response.json()}")
            return None
    def convert_sku(self, original_sku):
        conversions = {'airmini-adapter-for-ozone-cleaner': 'ozone-adapter', 'MBS91824':'CONSULTANT-PHYSICIAN-TELE','AUSTRALIA-POST-STANDARD-SIGNAT':'AUSPOST-STD-SIGN-DELV', 'BB-MBS12250': 'ZZBB-MBS12250', 'NTO38825': '38825', 'duracell-aa-battery-pk24-1190939': '1190939', 'Not Found': '61913', 'MYAIRSPIRAL/900PT560E': 'MYAIRSPIRAL', 'PressurePortConnectorOxy900HC452': '900HC452', 'Tmpl-NX554312': 'NX554312-THC', 'oximeter-converter-cable-36941': '36941', '1113604': '1113604NTO', 'philips-simplygo-dc-charger-1083692': '1083692', 'NTO-007961': '7961', 'remsleep-advanced-mouth-strips': 'remsleep-mouth-strips', 'NTO-37459': '37459', 'AirCurveExtendedwarranty1019820': '1019820', 'NTO37347': '37347', 'NTO-37436': '37436', 'NTO-37437': '37437', 'NTO-37439': '37439', 'NTO-37460': '37460', 'NTO-37461': '37461', 'NTO-37300': '37300', 'NTO-resmed-airtouch-f20-cushion-single-large': 'airtouch-f20-cush-each-lg', 'NTO-resmed-airtouch-f20-cushion-single-medium': 'airtouch-f20-cush-each-med', 'NTO-resmed-airtouch-f20-cushion-single-small': 'airtouch-f20-cush-each-sml', 'ResMedMirageActivaelbowassembly60125': '60125', 'NTO16387': '16387', 'NTO16613': '16613', 'NTO22001': '22001', 'NTO31333': '31333', 'NTO16569': '16569', 'silicone-cover-seal-for-idisc-hum': 'cover-seal-idisc-hum', 'smartmed-/-resvent-ihope-rs300-ventilator': 'smartmed-rs300-ventilator', 'NTO-IBR25STA': 'IBR25STA', 'NTO-IBR20CHT': 'IBR20CHT', 'NTO-idisc-portable-apap-device-idsc20a': 'IDSC20A', 'NTO-smartmed-ozone-disinfector-xd100': 'XD100', 'NTO-SmartMedOzoneDisinfectorRescomfXD200': 'SmartMedRescomfXD200', 'swift-fx-bella-pillows-mask-61564': '61564', 'swift-fx-nano-backstrap-grey-62290': '62290', 'KSM': 'KSMNTO', 'dreamstation-go-humidifier-ingh': 'ds-go-humidifier', '-42091': '42091', 'ipower-battery-for-idisc-devices-i36010': 'ipower-battery-i36010', 'NTOBHC-SL690035-02': 'BHC-SL690035-02', 'NTOBHC-SL690035-03': 'BHC-SL690035-03', 'NTO1125035': '1125035', 'NTO1125036': '1125036', 'NTO1125037': '1125037', 'NTO-1094060': '1094060', 'NTO-1094061': '1094061', 'NTO-resmed-airtouch-n20-cushion-single-LARGE': 'airtouch-n20-cushion-each-L', 'NTO-resmed-airtouch-n20-cushion-single-MEDIUM': 'airtouch-n20-cushion-each-M', 'NTO-resmed-airtouch-n20-cushion-single-SMALL': 'airtouch-n20-cushion-each-S', 'smartmed-ibreeze-/-idisc-heated-tube': 'I3603', 'NTO-1105161': '1105161', 'NTO1094060': '1094060', 'LVL3-HSAT-GEN': 'LVL3OSAGEN', 'RESMED-OXIMETRY-MODULE---HIRE': 'RESMED-OXIMETRY-MODULE-HIRE', 'NTO-P24R09PLK': 'P24R09PLK'}
        if original_sku in conversions:
            logging.info(f"Found SKU Conversion: {original_sku} -> {conversions[original_sku]}")
            return str(conversions[original_sku])[:30]
        else:
            return str(original_sku)[:30]

    # def get_invoices_by_id(self, ids):
    #     print()

    def get_invoice_by_id(self, id):
        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$filter=VendInvoiceID eq '{id}'",timeout=180)
        if response.status_code == 200:
            try:
                debug_data = response.json()
                # logging.info(f"Successfully got invoice id {response.json()[0]['ReferenceNbr']['value']} for id {id}")
                return response.json()[0]['ReferenceNbr']['value'], response.json()[0]["Amount"]['value'], response.json()[0]['id']
            except:
                return None, None, None
        else:
            logging.error(f"Error getting invoice id: {response.status_code} {response.json()}")
            return None, None

    def get_amount_of_invoices_by_id(self, id):
        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$filter=VendInvoiceID eq '{id}'",timeout=180)
        if response.status_code == 200:
            return len(response.json())


    def get_shopify_sales_order_by_id(self, id):
        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesOrder?$filter=Description eq '{id}'")
        if response.status_code == 200:
            try:
                # logging.info(f"Successfully got invoice id {response.json()[0]['ReferenceNbr']['value']} for id {id}")
                return response.json()[0]['OrderNbr']['value'],response.json()[0]['id']
            except:
                return None, None
        else:
            logging.error(f"Error getting invoice id: {response.status_code} {response.json()}")
            return None, None

    def get_shopify_sales_invoice_by_id(self, id):
        response = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$filter=Description eq '{id}'")
        if response.status_code == 200:
            try:
                # logging.info(f"Successfully got invoice id {response.json()[0]['ReferenceNbr']['value']} for id {id}")
                return response.json()[-1]['ReferenceNbr']['value'], response.json()[-1]['id']
            except:
                return None, None
        else:
            logging.error(f"Error getting invoice id: {response.status_code} {response.json()}")
            return None, None

    def delete_invoice(self, ref, guid):
        # response = self.session.put(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice", json={"id": guid, "delete": True, "type":{"value":"Invoice"}, "ReferenceNbr": {"value": ref}})
        response = self.session.delete(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice/{guid}")
        if response.status_code == 204:
            logging.info(f"Successfully deleted invoice {guid}")
            return True
        else:
            logging.error(f"Error deleting invoice: {response.status_code} {response.json()}")
            return False

    def update_shopify_invoice_data(self, invoice_id, date, myob_guid, vend_guid):

        response = self.session.put(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice", json={"id":myob_guid, "ReferenceNbr": {"value": invoice_id}, "Date": {"value": date}, "VendInvoiceID": {"value": vend_guid}}, headers={"If-Match": "*"},timeout=180)
        if response.status_code == 200:
            return True
        else:
            logging.error(f"Error updating invoice: {response.status_code} {response.json()}")
            return False

    async def _get_invoice_by_id(self, session, id):
        url = f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/SalesInvoice?$filter=CustomerOrder eq '{id}'"
        async with session.get(url, headers=self.session.headers, cookies=self.session.cookies) as response:
            return await response.json()

    async def _get_invoices_by_ids_async(self, sales):
        async with aiohttp.ClientSession(headers=self.session.headers, cookies=self.session.cookies) as session:
            tasks = [self._get_invoice_by_id(session, sale) for sale in sales]
            sales = await asyncio.gather(*tasks) 
            return [sale[0]['CustomerOrder']['value'] for sale in sales if sale]

    def get_invoices_by_ids(self, sales):
        return asyncio.run(self._get_invoices_by_ids_async(sales))

    @retry_on_exception(max_retries=3, wait_time=3, exceptions=(requests.exceptions.JSONDecodeError, requests.exceptions.RequestException))
    def release_payment(self, guid):
        response = self.session.post(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment/ReleasePayment", json={"entity": {"id": guid}}, timeout=180)
        if response.status_code == 202 or response.status_code == 200 or response.status_code == 204:
            logging.info(f"{response.headers['Location']} - Released Payment")
            logging.info(f"Released payment")
            return True
        else:
            logging.error(f"Error releasing payment: {response.status_code} {response.json()}")
            response.raise_for_status()
            return False

    def get_branch_cash_account(self, branch):
        # Return the cash account for the branch specified
        cash_accounts = {
            "ACAN": "CACLRACAN",
            "NGOS": "CACLRNGOS",
            "NMAS": "CACLRNMAS",
            "NPEN": "CACLRNPEN",
            "QBIL": "CACLRQBIL",
            "QCAI": "CACLRQCAI",
            "QCHE": "CACLRQCHE",
            "QGLA": "CACLRQGLA",
            "QGOL": "CACLRQGOL",
            "QIPS": "CACLRQIPS",
            "QMAC": "CACLRQMAC",
            "QMAR": "CACLRQMAR",
            "QMBH": "CACLRQMBH",
            "QMOR": "CACLRQMOR",
            "QMTG": "CACLRQMTG",
            "QSAN": "CACLRQSAN",
            "QTOO": "CACLRQTOO",
            "QTOW": "CACLRQTOW",
            "QTWG": "CACLRQTWG",
            "SADE": "CACLRSADE",
            "VBAL": "CACLRVBAL",
            "VBEN": "CACLRVBEN",
            "QCAI": "CACLRQCAI",
            "QHER": "CACLRQMBH",
            "VGEE": "CACLRVGEE",
            "NWOL": "CACLRNWOL",
        }
        return cash_accounts[branch]

    def get_branch_eft_account(self, branch):
        # Get the EFT account for the branch specified
        eft_accounts = {
            "ACAN": "EFTCLRACAN",
            "DVET": "EFTCLRDVET",
            "NGOS": "EFTCLRNGOS",
            "NMAS": "EFTCLRNMAS",
            "NPEN": "EFTCLRNPEN",
            "ONLI": "ONLINECLR",
            "QBIL": "EFTCLRQBIL",
            "QCAI": "EFTCLRQCAI",
            "QCHE": "EFTCLRQCHE",
            "QGLA": "EFTCLRQGLA",
            "QGOL": "EFTCLRQGOL",
            "QIPS": "EFTCLRQIPS",
            "QMAC": "EFTCLRQMAC",
            "QMAR": "EFTCLRQMAR",
            "QMBH": "EFTCLRQMBH",
            "QMOR": "EFTCLRQMOR",
            "QMTG": "EFTCLRQMTG",
            "QSAN": "EFTCLRQSAN",
            "QTOO": "EFTCLRQTOO",
            "QTOW": "EFTCLRQTOW",
            "QTWG": "EFTCLRQTWG",
            "SADE": "EFTCLRSADE",
            "VBAL": "EFTCLRVBAL",
            "VBEN": "EFTCLRVBEN",
            "QCAI": "EFTCLRQCAI",
            "QHER": "EFTCLRQMBH",
            "VGEE": "EFTCLRVGEE",
            "NWOL": "EFTCLRNWOL",
        }
        return eft_accounts[branch]

    def get_payment_by_myob_id(self,id):
        payment = self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment/{id}?$expand=ApplicationHistory")

        if payment.status_code == 200:
            return payment.json()
        else:
            data = payment.json()
            if 'exceptionMessage' in data and data['exceptionMessage'] == "No entity satisfies the condition.":
               return None
            logging.error(f"Error getting payment by id: {payment.status_code} {payment.json()}")
            return None

    def get_payment_by_vend_id(self,id):
        #https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment?$filter=PaymentRef eq '2c906f81-dfa2-87e7-11ee-8760682e72f3'
        return self.session.get(f"https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment?$filter=PaymentRef eq '{id}'").json()

    @retry_on_exception(max_retries=3, wait_time=5, exceptions=(requests.exceptions.JSONDecodeError, requests.exceptions.RequestException))
    def post_payment(self, sale_id, branch, customer_id, payment, sale_type, test_mode=False):
        logging.info(f"Processing Payment {payment['id']}")

        if payment['name'].strip().lower() in ['zzz myob eft', 'zzz myob ezidebit', 'zzzmyob ezidebit', 'zzzmyob eft', 'zzz myob centrepay']:
            logging.warning("Skipping zzz MYOB Payment")
            return None

        if sale_type == "Credit Memo":
            payment_type = "Refund"
        else:
            payment_type = "Payment"
            
        

        if payment['name'].strip().lower() == "cash" or payment['name'].strip().lower() == "refund cash":
            payment_method = "CASH"
            clr_acc = self.get_branch_cash_account(branch)
            logging.info(f"Got Cash Clr Acc {clr_acc} for branch {branch}") 
            # clr_acc = "CLRCASH"
        elif payment['name'].strip().lower() == "eftpos":
            payment_method = "EFTPOS"
            clr_acc = self.get_branch_eft_account(branch)
            logging.info(f"Got Eftpos Clr Acc {clr_acc} for branch {branch}") 
        elif payment['name'].strip().lower() == "afterpay":
            clr_acc = "CLRAFTP"
            payment_method = "AFTERPAY"
        elif payment['name'].strip().lower() == "zip":
            clr_acc = "CLRZIPP"
            payment_method = "ZIPPAY"
        elif payment['name'].strip().lower() == "zip money":
            clr_acc = "CLRZIPP"
            payment_method = "ZIPPAY"
        elif payment['name'].strip().lower() == "paypal" or payment['name'].strip().lower() == "paypal - shopify":
            clr_acc = "CLRPAYPAL"
            payment_method = "PAYPAL"
        elif payment['name'].strip().lower() == "certegy":
            clr_acc = "CLRCERT"
            payment_method = "CERTEGY"
        elif payment['name'].strip().lower() == "humm (certegy)":
            clr_acc = "CLRCERT"
            payment_method = "CERTEGY"          
        elif payment['name'] == "DVA":
            clr_acc = "DVACONTRA"
            payment_method = "DVA" 
        elif payment['name'] == "EFT":
            clr_acc = "NAB7047"
            payment_method = "EFT"
        elif payment['name'] == "NAB Transact":
            clr_acc = "CLREFTPOS"
            payment_method = "NABTRANSCT"
        elif payment['name'].strip().lower() == "shopify":
            payment_method = "SHOPIFY"
            clr_acc = "CLRSHOPIFY"
        elif payment['name'].strip().lower() == "store credit":
            payment_method = "STORECRED"
            clr_acc = "1RETAILCLR"
        elif payment['name'].strip().lower() == "jobfit":
            payment_method = "JOBFIT"
            clr_acc = "CLRJOBFIT"

        # Create Unique ID for payment...
        else:
            logging.error(f"Payment method {payment['name']} not found in MYOB")
            return None

        
        date = datetime.fromisoformat(payment['payment_date'])
        # Define the +10:00 timezone
        timezone_plus_10 = date + datetime.timedelta(hours=10)
        # Convert the UTC datetime to +10:00 timezone
        converted_datetime = timezone_plus_10.isoformat()
   

        if sale_type == "Credit Memo":
            payment_amount = -1 * payment['amount']
        else:
            payment_amount = payment['amount']

        payment_payload = {

            "ApplicationDate": {
                "value": converted_datetime
            },
            "Branch": {
                "value": branch
            },
            "BranchID": {
                "value":branch
            },

            "CashAccount": {
                "value": clr_acc
            },
            "CurrencyID": {
                "value": "AUD"
            },
            "CustomerID": {
                "value": customer_id
            },

            "Description": {
                "value": "2Gen Robot"
            },
            "DocumentsToApply": [
                {

                    "DocType": {
                        "value": sale_type
                    },
                    "ReferenceNbr": {
                        "value": sale_id
                    }
                }
            ],
            "PaymentAmount": {
                "value": payment_amount
            },
            "PaymentMethod": {
                "value": payment_method
            },
            "PaymentRef": {
                "value": payment['id']
            },
            "ReferenceNbr": {
                "value": "<NEW>"
            },
            "Status": {
                "value": "Balanced"
            },
            "Type": {
                "value": payment_type
            }
        }

        # print(json.dumps(payment_payload))
        if not test_mode:
            response = self.session.put("https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment", json=payment_payload,timeout=180)
            if response.status_code == 201 or response.status_code == 200:
                logging.info(f"Applied Payment {payment['id']} - {response.json()['ReferenceNbr']['value']}")
                return response.json()['id']
            else:
                logging.error(f"Error applying payment {payment['id']}: {response.status_code} {json.dumps(response.json())}")
                response.raise_for_status()
                return None
        else:
            logging.info(f"PAYMENT PAYLOAD: {json.dumps(payment_payload)}")

    def post_shopify_payment(self, sale_id, branch, customer_id, payment, sale_type):

        if payment['name'].strip().lower() == "eftpos":
            logging.debug(f"Got SHOPIFY Payment") 
            payment_method = "SHOPIFY"
            clr_acc = "CLRSHOPIFY"

        elif payment['name'].strip().lower() == "afterpay":
            clr_acc = "CLRAFTP"
            payment_method = "AFTERPAY"
        elif payment['name'].strip().lower() == "zip":
            clr_acc = "CLRZIPP"
            payment_method = "ZIPPAY"
        elif payment['name'].strip().lower() == "paypal":
            clr_acc = "CLRPAYPAL"
            payment_method = "PAYPAL"
        elif payment['name'].strip().lower() == "certegy":
            clr_acc = "CLRCERT"
            payment_method = "CERTEGY"
        elif payment['name'].strip().lower() == "humm (certegy)":
            clr_acc = "CLRCERT"
            payment_method = "CERTEGY"          
        elif payment['name'] == "DVA":
            clr_acc = "DVACONTRA"
            payment_method = "DVA" 
        elif payment['name'] == "EFT":
            clr_acc = "NAB7047"
            payment_method = "EFT"
        elif payment['name'] == "NAB Transact":
            clr_acc = "NABTRNCLR"
            payment_method = "NABTRANSCT"

        # Create Unique ID for payment...
        else:
            logging.error(f"Payment method {payment['name']} not found in MYOB")
            return None


        
        date = datetime.fromisoformat(payment['payment_date'])
        # Define the +10:00 timezone
        timezone_plus_10 = date + datetime.timedelta(hours=10)
        # Convert the UTC datetime to +10:00 timezone
        converted_datetime = timezone_plus_10.isoformat()

        payment_payload = {

            "ApplicationDate": {
                "value": converted_datetime
            },
            "Branch": {
                "value": branch
            },
            "BranchID": {
                "value":branch
            },

            "CashAccount": {
                "value": clr_acc
            },
            "CurrencyID": {
                "value": "AUD"
            },
            "CustomerID": {
                "value": customer_id
            },

            "Description": {
                "value": "2Gen Robot"
            },
            "OrdersToApply": [
                {

                    "OrderType": {
                        "value": sale_type
                    },
                    "OrderNbr": {
                        "value": sale_id
                    }
                }
            ],
            "PaymentAmount": {
                "value": payment['amount']
            },
            "PaymentMethod": {
                "value": payment_method
            },
            "PaymentRef": {
                "value": payment['id']
            },
            "ReferenceNbr": {
                "value": "<NEW>"
            },
            "Status": {
                "value": "Balanced"
            },
            "Type": {
                "value": "Payment"
            }
        }

        # print(json.dumps(payment_payload))

        response = self.session.put("https://cpap.myobadvanced.com/entity/TwoGenSync/22.200.001/Payment", json=payment_payload)
        if response.status_code == 201 or response.status_code == 200:
            logging.debug(f"Applied Payment {response.json()['ReferenceNbr']['value']}")
            return response.json()['id']
        else:
            logging.error(f"Error applying payment {payment['id']} {response.status_code} {json.dumps(response.json())}")
            return None
