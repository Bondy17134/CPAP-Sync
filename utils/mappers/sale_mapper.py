

from datetime import datetime, timedelta
import json
import logging

from utils.mappers.branch_mapper import BranchMapper


class SaleMapper:
    @staticmethod
    def map_lightspeed_sale_to_myob(sale, myob_customer_id, branch, products, registers, lightspeed_api, myob_session):
        #Test Customer 1208554 - Test 2Gen Import
        
        sku_list = [
        "ADELAIDE",
        "BALLARAT",
        "BENDIGO",
        "CANBERRA",
        "MASOT",
        "MASCOT",
        "PENRITH",
        "GOSFORD",
        "GOLDCOAST",
        "IPSWICH",
        "MTGRAVATT",
        "CHERMSIDE",
        "MORAYFIELD",
        "MAROOCHYDORE",
        "MARYBOROUGH",
        "TOOWOOMBA",
        "GLADSTONE",
        "BILOELA",
        "MACKAY",
        "TOWNSVILLE",
        "CAIRNS"
        ]

        if sale['total_price'] < 0:
            sale_type = "Credit Memo"
        else:
            sale_type = "Invoice"
        logging.debug(f"Sale Type: {sale_type}")

        # Parse sale date - handle both ISO format and Z suffix
        sale_date_str = sale['sale_date']
        if sale_date_str.endswith('Z'):
            sale_date_str = sale_date_str.replace('Z', '+00:00')
        date = datetime.fromisoformat(sale_date_str)
        # Define the +10:00 timezone
        timezone_plus_10 = date + timedelta(hours=10)
        # Convert the UTC datetime to +10:00 timezone
        converted_datetime = timezone_plus_10.isoformat()
    


        warehouse = BranchMapper.map_branch_to_warehouse(branch)

        if sale['source'] == "SHOPIFY":
            branch = "ONLI"
            warehouse = "DC BUNDALL"
            
        if sale['note']:
            sale['note'] = sale['note'].replace("\n", " ").replace('\"', "'")

        myob_payload = {
            "note": {"value": sale['note']},
            "VendInvoiceID": {"value": sale['id']}, 
            "VendRef"   : {"value": sale['invoice_number']},
            "CustomerOrder": {"value": sale['invoice_number']},
            #"Amount": {"value": sale['total_price']},
            "CustomerID": {"value": myob_customer_id},
            "FinancialDetails": {
                "CustomerTaxZone": {"value": "DOMINC"},
            },
            "Date": {"value": converted_datetime},
            "DueDate": {"value": converted_datetime},
            "Description": {"value": "2Gen Robot"},
            "Terms": {"value": "CASHONLY"},
            "Details": [],
            "Type": {"value": sale_type},
            "Location1": {"value": "MAIN"},
            #"DueDate": "",
            "LinkBranch": {"value": branch},
            "FinancialBranch": {"value": branch},
            #"PostPeriod": {"value": f"{datetime.strftime(date + relativedelta(months=+6), '%m%Y')}"},
            "ReferenceNbr": {"value": "<NEW>"},
            "TaxTotal": {"value": abs(sale['total_tax'])},
            # "ApplicationsInvoice": [
        
            # ]
        }

        for line_item in sale['line_items']:
            
            product = products[line_item['product_id']]

            if 'is_composite' in product:
                if product['is_composite']:
                    logging.info(f"Composite product {product['name']} found")
                    skip_sale = False
                    product_bom = lightspeed_api.get_kit_component_ids(product['id'])
                    if not product_bom:
                        logging.error(f"Composite product {product['name']} has no components")
                        continue
                    
                    for component in product_bom:

                        if sale_type == "Credit Memo":
                            qty = product_bom[component] * -1
                        else:
                            qty = product_bom[component]

                        if not qty:
                            qty = 1
                        
                        component_product = products[component]
                        trans_desc = component_product['name']
                        myob_sku = myob_session.get_inventory(component_product['sku'])
                        
                        if myob_sku == "REMOTEMONITORINGPACK":
                            myob_sku = "MISCELLANEOUSITEM"
                            
                        

                        if not myob_sku:
                            logging.error(f"Product {component_product['sku']} not found in MYOB as non stock Item or stock item!")
                            trans_desc = component_product['sku']
                        
                        myob_payload["Details"].append({
                            "UnitPrice": {"value": 0},
                            "ExtendedPrice": {"value": 0},
                            "Location": {"value": "MAIN"},
                            "WarehouseID": {"value": warehouse},
                            "BranchID": {"value": branch},
                            "DiscountAmount": {"value": 0},
                            "InventoryID": {"value": myob_sku},
                            "Qty": {"value": qty},
                            "TransactionDescription": {"value": trans_desc} 
                        }) 
                    
                
            if sale_type == "Credit Memo":
                line_item['quantity'] = line_item['quantity'] * -1
                # line_item['total_price'] = line_item['total_price'] * -1
                #line_item['total_discount'] = line_item['total_discount'] * -1
                # line_item['total_tax'] = line_item['total_tax'] * -1



            trans_desc = product['name']
            if product['sku'] == "PATIENTNOTES":
                continue
        
            if line_item['myob_sku'] in ["MAROOCHYDORE", 'RETURN-OF-EQUIPMENT-HIRE-DEDUC','RETURN-OF-EQUIPMENT---HIRE-DED', 'HC360/MYAIRVOCHAMBER1']: 
                logging.warning(f"Product {line_item['myob_sku']} is being converted to misc item")
                line_item['myob_sku'] = "MISCELLANEOUSITEM"

            if line_item['myob_sku'] in sku_list:
                continue

            #It looks like the discount affects the unit price in lightspeed, so the actual unit price is + discount...
            #Extended price appears to be that then unit price * quantity, which *should* match total price on lightspeed
            #Post logic will report if totals dont match from lightspeed to myob

            #if -ve quantity and discount + total + tax = 0 -> then its an exchange and ignore total discount
            #print(line_item['total_discount'] + line_item['total_price'] + line_item['total_tax'])
            if line_item['quantity'] < 0 and line_item['total_discount'] + line_item['total_price'] + line_item['total_tax'] == 0:
                logging.warning(f"Exchange detected for {line_item['myob_sku']}")
                line_item['total_discount'] = 0
                line_item['unit_discount'] = 0

            elif line_item['quantity'] < 0 and line_item['total_discount'] > 0:
                line_item['total_discount'] *= -1
            elif line_item['quantity'] > 0 and line_item['total_discount'] < 0:
                line_item['total_discount'] = abs(line_item['total_discount'])

            myob_payload["Details"].append(  {
                #"note": "",
                "UnitPrice": {"value": line_item['unit_price'] + abs(line_item['unit_discount']) + line_item['unit_tax']},
                #"ExtendedPrice": {"value": line_item['total_price'] + line_item['total_tax']},
                "Location": {"value": "MAIN"},
                "WarehouseID": {"value": warehouse},
                "BranchID": {"value": branch},
                "DiscountAmount": {"value": line_item['total_discount']},
                "InventoryID": {"value": line_item['myob_sku']},
                "Qty": {"value": line_item["quantity"]},
                "TransactionDescription": {"value": trans_desc} 
                }
            )


        logging.debug(f"MYOB Payload: {json.dumps(myob_payload['Details'], indent=4)}")

        return myob_payload

    @staticmethod
    def map_lightspeed_shopify_sale_to_myob(sale, customer_id, branch, products, registers, lightspeed_api, myob_session, billing_address, shipping_address):
        #Test Customer 1208554 - Test 2Gen Import

        if sale['total_price'] < 0:
            sale_type = "Credit Memo"
        else:
            sale_type = "IN"
        logging.debug(f"Sale Type: {sale_type}")

        # Parse sale date - handle both ISO format and Z suffix
        sale_date_str = sale['sale_date']
        if sale_date_str.endswith('Z'):
            sale_date_str = sale_date_str.replace('Z', '+00:00')
        date = datetime.fromisoformat(sale_date_str)
        # Define the +10:00 timezone
        timezone_plus_10 = date + timedelta(hours=10)
        # Convert the UTC datetime to +10:00 timezone
        converted_datetime = timezone_plus_10.isoformat()


        warehouse = BranchMapper.map_branch_to_warehouse(branch)

        # if sale['source'] == "SHOPIFY":
        #     branch = "ONLI"
        #     warehouse = "DC BUNDALL"

        myob_payload = {
            "note": {"value": f"DW - {sale['note']}"},
            "Description": {"value": sale['id']}, 
            "ExternalRef"   : {"value": sale['invoice_number']},
            "CustomerOrder": {"value": sale['invoice_number']},
            "CustomerID": {"value": customer_id},
            "FinancialSettings": {
                "CustomerTaxZone": {"value": "DOMINC"},
                "Branch": {"value": branch},
                "InvoiceDate": {"value": converted_datetime},
            },
            "Date": {"value": converted_datetime},
            "RequestedOn": {"value": converted_datetime},
            "BillToAddress": {   
                "AddressLine1": {"value": billing_address['address1']},
                "AddressLine2": {"value": billing_address['address2']},
                "City": {"value": billing_address['city']},
                "State": {"value": billing_address['province_code']},
                "PostalCode": {"value": billing_address['zip']},
                "Country": {"value": billing_address['country_code']},
                "Override": {"value": "true"}
            },
            "ShipToAddress": {
                "AddressLine1": {"value": shipping_address['address1']},
                "AddressLine2": {"value": shipping_address['address2']},
                "City": {"value": shipping_address['city']},
                "State": {"value": shipping_address['province_code']},
                "PostalCode": {"value": shipping_address['zip']},
                "Country": {"value": shipping_address['country_code']},
                "Override": {"value": "true"}
            },
            "Details": [],
            "OrderType": {"value": sale_type},
            "LinkBranch": {"value": branch},
            #"OrderNbr": {"value": "<NEW>"},
            "TaxTotal": {"value": abs(sale['total_tax'])}
        }

        for line_item in sale['line_items']:
            
            product = products[line_item['product_id']]

            if 'is_composite' in product:
                if product['is_composite']:
                    logging.info(f"Composite product {product['name']} found")
                    skip_sale = False
                    product_bom = lightspeed_api.get_kit_component_ids(product['id'])
                    if not product_bom:
                        logging.error(f"Composite product {product['name']} has no components")
                        #continue

                    for component in product_bom:
                        
                        component_product = products[component]
                        trans_desc = component_product['name']
                        myob_sku = myob_session.get_inventory(component_product['sku'])
                        
                        if myob_sku == "REMOTEMONITORINGPACK":
                            myob_sku = "MISCELLANEOUSITEM"

                        if not myob_sku:
                            logging.error(f"Product {component_product['sku']} not found in MYOB as non stock Item or stock item!")
                            trans_desc = component_product['sku']
                        
                        myob_payload["Details"].append({
                            "UnitPrice": {"value": "0"},
                            "ExtendedPrice": {"value": "0"},
                            "Location": {"value": "MAIN"},
                            "WarehouseID": {"value": warehouse},
                            "BranchID": {"value": branch},
                            "DiscountAmount": {"value": "0"},
                            "InventoryID": {"value": myob_sku},
                            "OrderQty": {"value": int(product_bom[component])},
                            "TransactionDescription": {"value": trans_desc} 
                        }) 
                    

            trans_desc = product['name']
            if product['sku'] == "PATIENTNOTES":
                continue


            if line_item['myob_sku'] == "REMOTEMONITORINGPACK": #or line_item['myob_sku'] == "AUSTRALIA-POST-EXPRESS-SIGNATU":
                line_item['myob_sku'] = "MISCELLANEOUSITEM"
        
            #It looks like the discount affects the unit price in lightspeed, so the actual unit price is + discount...
            #Extended price appears to be that then unit price * quantity, which *should* match total price on lightspeed
            #Post logic will report if totals dont match from lightspeed to myob



            myob_payload["Details"].append(  {
                #"note": "",
                "UnitPrice": {"value": abs(line_item['unit_price']) + abs(line_item['unit_discount']) + abs(line_item['unit_tax'])},
                #"ExtendedPrice": {"value": abs(line_item['total_price']) + abs(line_item['total_tax'])},
                "Location": {"value": "MAIN"},
                "WarehouseID": {"value": warehouse},
                "BranchID": {"value": branch},
                "DiscountAmount": {"value": abs(line_item['total_discount'])},
                "InventoryID": {"value": line_item['myob_sku']},
                "OrderQty": {"value": line_item["quantity"]},
                "TransactionDescription": {"value": trans_desc} 
                }
            )


        logging.debug(f"MYOB Payload: {myob_payload}")

        return myob_payload