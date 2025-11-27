import requests
import logging
import aiohttp
import asyncio
import urllib.parse

class KlaviyoAPI:
    def __init__(self, config):
        self.headers = {"Authorization": f"Klaviyo-API-Key {config.klaviyo_token}", "Accept": "application/vnd.api+json", "revision": "2025-04-15"}
        self.base_url = "https://a.klaviyo.com/api"
        
    def get_profiles(self):
        url = f"{self.base_url}/profiles"
        response = requests.get(url, headers=self.headers)
        print(f"DEBUG status: {response.status_code} + \n{response.text}")
        return response.json()
    
    def get_all_profiles(self):
        data = []
        total = 0
        url = f"{self.base_url}/profiles?fields[profile]=email&page[size]=100"
        response = requests.get(url, headers=self.headers).json()
        #print(f"DEBUG initial response: {response}")
        #print(f"DEBUG initial links: {response['links']}")
        #print(f"DEBUG {response['data']}")
        data.extend(profile['attributes']['email'] for profile in response['data'] if 'email' in profile['attributes'] and profile['attributes']['email'] != '')
        while response['links']['next']:
            total += len(response['data'])
            logging.info(f"Total Profiles Retrieved: {total}")
            url = response['links']['next']
            response = requests.get(url, headers=self.headers).json()
            data.extend(profile['attributes']['email'] for profile in response['data'] if 'email' in profile['attributes'] and profile['attributes']['email'] != '')
        return data

    
    def get_by_url(self, url):
        response = requests.get(url, headers=self.headers)
        print(f"DEBUG status: {response.status_code} + \n{response.text}")

        return response.json()
    
    # async def get_profile_by_email(self, session, email):
    #     filter_string = f"equals(email,'{email}')"
    #     encoded_filter = urllib.parse.quote(filter_string)
    #     url = f"{self.base_url}/profiles?filter={encoded_filter}&fields[profile]=email"

    #     async with session.get(url) as response:
    #         if response.status == 200:
    #             return await response.json()
    #         elif response.status == 400:
    #             text = await response.text()
    #             logging.error(f"Bad request for {email}: {response.status} - {text}")
    #             raise ValueError(f"Bad request for {email}: {response.status} - {text}")
    #         else:
    #             text = await response.text()
    #             logging.error(f"Error fetching profile for {email}: {response.status} - {text}")
    #             return None

    # async def _get_profiles_from_emails_async(self, emails):
    #     connector = aiohttp.TCPConnector(ssl=False)
    #     async with aiohttp.ClientSession(connector=connector, headers=self.headers) as session:
    #         tasks = [self.get_profile_by_email(session, email) for email in emails]
    #         profiles = await asyncio.gather(*tasks, return_exceptions=True)

    #         result = []
    #         for profile, email in zip(profiles, emails):
    #             if isinstance(profile, Exception):
    #                 logging.warning(f"Skipping {email} due to error: {profile}")
    #                 continue
    #             if profile and 'data' in profile and profile['data']:
    #                 result.append(profile['data'][0]['attributes']['email'])

    #         return result

    # def get_profiles_from_emails(self, emails):
    #     return asyncio.run(self._get_profiles_from_emails_async(emails))


    def get_profile_by_email(self, email):

        filter_string = f"equals(email,'{email}')"
        encoded_filter = urllib.parse.quote(filter_string)
        url = f'{self.base_url}/profiles?filter={encoded_filter}&additional-fields[profile]=subscriptions'
        response = requests.get(url, headers=self.headers)
        print(f"DEBUG status: {response.status_code} + \n{response.text}")

        if response.status_code != 200:
            logging.error(f"Error fetching profile for {email}: {response.status_code} - {response.text}")
            return None
        
        if response.status_code == 400:
            logging.error(f"Bad request for {email}: {response.status_code} - {response.text}")
            #Figure out a way to error and handle this gracefully
            raise ValueError(f"Bad request for {email}: {response.status_code} - {response.text}")

        
        return response.json()['data']
    
    def create_profile(self, email, first_name, last_name, phone, mobile, customer_code, address, dob, customer_group, company_name, source):

        phone_number = phone if phone else mobile
        #Convert phone number to E.164 format if it exists
        if phone_number:
            phone_number = phone_number.replace(" ", "").replace("-", "")
            if not phone_number.startswith("+"):
                phone_number = f"+61{phone_number}"
        
        url = f"{self.base_url}/profiles"
        payload = {
        "data": {
            "type": "profile",
            "attributes": {
                "first_name": first_name,
                "last_name": last_name,
                "email": email.strip().lower(),
                "phone_number": phone_number,
                "external_id": customer_code,
                #"location": address,
                "properties": {
                    "DOB": dob,
                    "Source": source,
                    "LS Customer Group": customer_group,
                    "LS Company Name": company_name,
     
                }
            }
        }
        }
        response = requests.post(url, headers=self.headers, json=payload)
        print(f"DEBUG status: {response.status_code} +  {response.text}")

        # Duplicate profile handling
        if response.status_code == 409:
            logging.error(f"Profile already exists for {email}: {response.status_code} - {response.text}")
            return None
        
        if response.status_code == 400:
            logging.error(f"Error creating profile for {email}: {response.status_code} - {response.text}")
            return None
        return response.json()['data']

        
    
    
    
    def create_event(self, event_data):
        url = f"{self.base_url}/events"
        response = requests.post(url, headers=self.headers, json=event_data)
        
        if response.status_code != 202:
            logging.error(f"Error creating event: {response.status_code} - {response.text}")
            return None
        logging.info("Event created successfully")
        return True
    
    def add_to_list(self, profile_id, list_id):
        url = f"{self.base_url}/lists/{list_id}/relationships/profiles"
        payload = {
            "data": [
                {
                "type": "profile",
                "id": profile_id
                }
            ]
            }
        response = requests.post(url, headers=self.headers, json=payload)
        
        if response.status_code != 204:
            logging.error(f"Error adding profile {profile_id} to list {list_id}: {response.status_code} - {response.text}")
            return None
        
        return True
    
    def remove_from_list(self, profile_id, list_id):
        url = f"{self.base_url}/lists/{list_id}/relationships/profiles"
        payload = {
            "data": [
                {
                "type": "profile",
                "id": profile_id
                }
            ]
            }
        response = requests.delete(url, headers=self.headers, json=payload)
        
        if response.status_code != 204:
            logging.error(f"Error removing profile {profile_id} from list {list_id}: {response.status_code} - {response.text}")
            return None
        
        return True