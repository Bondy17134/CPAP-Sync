import logging
from datetime import datetime, timedelta
from classes import Config, LightspeedAPI, KlaviyoAPI
import json
# Colours for terminal output (optional)
timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
log_filename = f"error_{timestamp}.log"
logging.addLevelName(logging.WARNING, "\033[1;31m%s\033[1;0m" % logging.getLevelName(logging.WARNING))
logging.addLevelName(logging.ERROR, "\033[1;41m%s\033[1;0m" % logging.getLevelName(logging.ERROR))
logging.addLevelName(logging.CRITICAL, "\033[1;41m%s\033[1;0m" % logging.getLevelName(logging.CRITICAL))

# File handler for capturing warning and above level logs
file_handler = logging.FileHandler(f"logs/{log_filename}")
file_handler.setLevel(logging.INFO)
file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(file_formatter)
logging.getLogger().addHandler(file_handler)
logging.getLogger().setLevel(logging.INFO)
# Stream handler for terminal output
stream_handler = logging.StreamHandler()
stream_handler.setLevel(logging.INFO)
stream_formatter = logging.Formatter('%(levelname)s - %(message)s')
stream_handler.setFormatter(stream_formatter)
logging.getLogger().addHandler(stream_handler)
logging.getLogger().setLevel(logging.INFO)


DS_CUSTOMER_MASTER_LIST_ID = "V3s9Uu"
MASTER_CUSTOMER_LIST_ID = "Yd9Dcu"


def main():
    logging.info("Starting Post Study Consult Processing")
    config = Config()
    lightspeed_api = LightspeedAPI(config)
    klaviyo_api = KlaviyoAPI(config)

    page = 1

    data = klaviyo_api.get_all_profiles()
    #Write data to flat txt file with \n for now
    with open(f'./data/klaviyo_profiles.txt', 'w') as f:
        for profile in data:
            f.write(f"{profile}\n")


def get_lightspeed_emails():
    logging.info("Starting Post Study Consult Processing")
    config = Config()
    lightspeed_api = LightspeedAPI(config)
    page = 1

    product_ids = ['56f6e5c4-fab1-d058-2114-bbcf49f5586c', '51cb055d-8e80-47c7-b6ac-55c1bafe60db', '4861e751-ee9a-4ca8-a84d-a302b6169393', 'eea58f8d-45a3-ea3a-6f26-cf87e1da1591', '65390a0f-8e01-8fae-5be6-9e4ffac41d79', '5ccd6337-dcfb-4d26-8b00-1279c344a36a', '857337ed-9617-4ab1-8728-7e8eda80b0bb', '0379490a-35b6-4f17-9b66-5556f3b8ac4c', '5a6c550a-f6d2-4cfc-acac-cf52cd40e33c', 'd36c1ae6-f589-4ea0-aa52-e840a534a57f', '023c72a6-e9f1-11ea-e2fd-7ef06fb09ded', 'b9e4ecea-f7f0-6690-557f-c6ad904a6096', '0af7b240-abf1-11e8-eddc-6fcdd9dfd322', '023c72a6-e9f1-11ea-e2fd-7ef0f9eba67b', 'd022c988-3e18-6a80-3888-3c37150aeee3', '0f4c1897-c4ae-4945-b972-b5e3e9edf798', '06503ad6-b624-a1b9-6c75-3790f5d5c1ad', '0af7b240-abf1-11e7-eddc-b886d623e6f6', '95bdfa20-f878-4798-6521-51fe37fbf6c3', 'f73dae26-d84f-4b7a-8442-ee921c8305c1','5b619608-a17a-7915-5f79-c4f4adf35a29', "9992e1a9-558f-48be-9e86-d51cf3969697","154e247d-efa8-1e0f-d400-a03a70d1899c", "ad887ea0-599e-262e-96e5-dedb0e431fed","5a7f58de-b36d-0b3c-5ec1-e0436c7718b3","0529738c-7865-4089-8e75-b9f50bc4cb28","07018084-f703-4cae-aa7c-19d45957392a","fef24281-78df-4d8a-a882-78b6fea28d16","023c72a6-e9f1-11ea-e2fd-7eecf02ff839", "023c72a6-e9f1-11ea-e2fd-7eecf066d637","023c72a6-e9f1-11ea-e2fd-7eecf090267e","8ffd6a1d-412b-350a-d12d-af5423b5368e","092cb50d-8bf3-69fc-4e81-68540d40856c","820fa47f-68ee-93a2-8d34-8ca2f340a2cb","04c3071a-6c6d-49c0-8083-36e824390986","023c72a6-e9f1-11ea-e2fd-7ef0fe25f3f9"]
    


    for date in [
        ['2025-01-01', '2025-01-10'],
        ['2025-01-10', '2025-01-20'],
        ['2025-01-20', '2025-01-31'],
        ['2025-02-01', '2025-02-10'],
        ['2025-02-10', '2025-02-20'],
        ['2025-02-20', '2025-02-28'],
        ['2025-03-01', '2025-03-10'],
        ['2025-03-10', '2025-03-20'],
        ['2025-03-20', '2025-03-31'],
        ['2025-04-01', '2025-04-10'],
        ['2025-04-10', '2025-04-20'],
        ['2025-04-20', '2025-04-30'],
        ['2025-05-01', '2025-05-10'],
        ['2025-05-10', '2025-05-20'],
        ['2025-05-20', '2025-05-31'],
        ['2025-06-01', '2025-06-10'],
        ['2025-06-10', '2025-06-20'],
        ['2025-06-20', '2025-06-30'],
        ['2025-07-01', '2025-07-10'],
        ['2025-07-10', '2025-07-18']]:

        date_to = date[1]
        date_from = date[0]

        logging.info(f"Processing Sales from {date_from} to {date_to}")

        sales = lightspeed_api.get_sales(date_from, date_to)

        #Filter sales that have a product of the above in the line items
        filtered_sales = [sale for sale in sales if any([line_item['product_id'] in product_ids for line_item in sale['line_items']])]


        logging.info(f"Total Sales Filtered: {len(filtered_sales)}")
        customers = lightspeed_api.get_customers_from_sales(filtered_sales)
        logging.info(f"Total Customers with Email: {len(customers)}")
        
        #Write to a flat txt file with \n for now
        with open(f'./data/lightspeed_filtered_emails_newsku_{date_from}_{date_to}.txt', 'w') as f:
            for customer in customers:
                if customer:
                    f.write(f"{customer}\n")
                    logging.info(f"Email: {customer}")


def consolidate_data_files():
    logging.info("Consolidating Data Files")
    import os
    import glob

    # Get all data files
    data_files = glob.glob('./data/lightspeed_filtered_emails_newsku_*.txt')
    
    consolidated_data = []
    
    for file in data_files:
        with open(file, 'r') as f:
            lines = f.readlines()
            consolidated_data.extend([line.strip() for line in lines if line.strip()])
    
    consolidated_data = list(set(consolidated_data))  # Remove duplicates
    # Write consolidated data to a new file
    with open('./data/consolidated_lightspeed_emails_filtered_newsku.txt', 'w') as f:
        logging.info(f"Writing {len(consolidated_data)} unique emails to consolidated_lightspeed_emails.txt")
        for email in consolidated_data:
            f.write(f"{email}\n")
    
    logging.info(f"Consolidated {len(consolidated_data)} emails into consolidated_lightspeed_emails.txt")

    
def compare_files():
    #Open the filtered emails file, the emails file, and the klaviy

    with open('./data/consolidated_lightspeed_emails_filtered.txt', 'r') as f:
        filtered_lightspeed_emails = set(line.strip() for line in f if line.strip())

    with open('./data/consolidated_lightspeed_emails_filtered_newsku.txt', 'r') as f:
        filtered_lightspeed_emails_newsku = set(line.strip() for line in f if line.strip())

    with open('./data/klaviyo_profiles.txt', 'r') as f:
        klaviyo_emails = set(line.strip() for line in f if line.strip())

    with open('./data/consolidated_lightspeed_emails.txt', 'r') as f:
        lightspeed_emails = set(line.strip() for line in f if line.strip())

    # Find emails in filtered lightspeed that are not in klaviyo
    filtered_lightspeed_not_in_klaviyo = filtered_lightspeed_emails - klaviyo_emails
    filtered_lightspeed_newsku_not_in_klaviyo = filtered_lightspeed_emails_newsku - klaviyo_emails
    lightspeed_not_in_klaviyo = lightspeed_emails - klaviyo_emails
    

    #totals

    logging.info(f"Total filtered lightspeed emails: {len(filtered_lightspeed_emails)}")
    logging.info(f"Total klaviyo emails: {len(klaviyo_emails)}")
    logging.info(f"Total lightspeed emails: {len(lightspeed_emails)}")

    logging.info(f"Total filtered lightspeed emails not in klaviyo: {len(filtered_lightspeed_not_in_klaviyo)}")
    logging.info(f"Total lightspeed emails not in klaviyo: {len(lightspeed_not_in_klaviyo)}")
    logging.info(f"Total filtered lightspeed newsku emails not in klaviyo: {len(filtered_lightspeed_newsku_not_in_klaviyo)}")                             

if __name__ == "__main__":
    compare_files()
