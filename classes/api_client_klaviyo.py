import requests
import logging
import asyncio
import urllib.parse
import time
import re

"""
Purpose: Handles ALL communication with Klaviyo Marketing API

  What it does:
  - Creates customer profiles in Klaviyo
  - Searches for profiles by email
  - Creates marketing events (purchases, trials, etc.)
  - Manages list memberships (add/remove customers from lists)
  - Gets profile data including subscriptions
"""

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
        """Fetch a profile by email. Klaviyo does not support include=lists when listing profiles,
        so first fetch the profile list, then request the single profile with include=lists.
        Returns a list of profile objects (to remain compatible with callers).
        """
        # Basic validation and sanitization
        if not email or not isinstance(email, str):
            logging.warning(f"Invalid email provided for lookup: {email}")
            return None
        email = email.strip().lower()
        # remove control characters and internal whitespace
        email = re.sub(r'[\r\n\t]', '', email)
        email = re.sub(r'\s+', '', email)
        # quick regex to filter obviously invalid emails
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            logging.warning(f"Skipping profile lookup for invalid email: {email}")
            return None

        # Escape single quotes in email
        safe_email = email.replace("'", "\\'")
        filter_string = f"equals(email,'{safe_email}')"
        params = {
            'filter': filter_string,
            'additional-fields[profile]': 'subscriptions'
        }
        url = f'{self.base_url}/profiles'

        max_attempts = 3
        for attempt in range(1, max_attempts + 1):
            try:
                response = requests.get(url, headers=self.headers, params=params, timeout=10)
            except requests.RequestException as e:
                logging.error(f"Error fetching profile list for {email}: {e}")
                if attempt < max_attempts:
                    time.sleep(2 ** (attempt - 1))
                    continue
                return None

            print(f"DEBUG status: {response.status_code} + \n{response.text}")

            if response.status_code == 200:
                data = response.json().get('data', [])
                if not data:
                    return None

                # Fetch the single profile with lists included
                profile_id = data[0].get('id')
                detail_url = f"{self.base_url}/profiles/{profile_id}"
                detail_params = {'include': 'lists', 'additional-fields[profile]': 'subscriptions'}

                for d_attempt in range(1, max_attempts + 1):
                    try:
                        dresp = requests.get(detail_url, headers=self.headers, params=detail_params, timeout=10)
                    except requests.RequestException as e:
                        logging.error(f"Error fetching profile detail for {email}: {e}")
                        if d_attempt < max_attempts:
                            time.sleep(2 ** (d_attempt - 1))
                            continue
                        return [data[0]]

                    print(f"DEBUG detail status: {dresp.status_code} + \n{dresp.text}")

                    if dresp.status_code == 200:
                        return [dresp.json().get('data')]

                    if dresp.status_code == 400:
                        logging.error(f"Bad request fetching profile detail for {email}: {dresp.status_code} - {dresp.text}")
                        # fall back to returning the basic profile
                        return [data[0]]

                    if dresp.status_code == 429 or dresp.status_code >= 500:
                        logging.warning(f"Transient error fetching profile detail for {email}: {dresp.status_code} - retrying (attempt {d_attempt})")
                        if d_attempt < max_attempts:
                            time.sleep(2 ** (d_attempt - 1))
                            continue
                        logging.error(f"Failed to fetch profile detail for {email} after {max_attempts} attempts: {dresp.status_code} - {dresp.text}")
                        return [data[0]]

                    logging.error(f"Error fetching profile detail for {email}: {dresp.status_code} - {dresp.text}")
                    return [data[0]]

            if response.status_code == 400:
                logging.error(f"Bad request for {email}: {response.status_code} - {response.text}")
                raise ValueError(f"Bad request for {email}: {response.status_code} - {response.text}")

            if response.status_code == 429 or response.status_code >= 500:
                logging.warning(f"Transient error fetching profile for {email}: {response.status_code} - retrying (attempt {attempt})")
                if attempt < max_attempts:
                    time.sleep(2 ** (attempt - 1))
                    continue
                logging.error(f"Failed to fetch profile for {email} after {max_attempts} attempts: {response.status_code} - {response.text}")
                return None

            logging.error(f"Error fetching profile for {email}: {response.status_code} - {response.text}")
            return None
    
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