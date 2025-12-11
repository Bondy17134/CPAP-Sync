from classes.config.klaviyo_config import KlaviyoConfig
import requests 
import logging

"""
Purpose: Handles ALL communication with Homebase (Sleep Testing Australia) API

  What it does:
  - Authenticates with username/password, gets bearer token
  - Fetches patient records with date ranges
  - Gets individual patient details by ID
  - Fetches sleep study records (filtered by "Booked" status)
"""

class HomebaseAPI:
    def __init__(self, config):
        self.user = config.homebase_user
        self.password = config.homebase_password
        self.base_url = config.homebase_url
        self.headers = {"Content-Type": "application/json"}
        self.token = self.login()

    def login(self):
        url = f"{self.base_url}/login"

        # x-www-form-urlencoded
        payload = {
            "email": self.user,
            "password": self.password
        }

        print("DEBUG: login() URL", url)
        print("DEBUG: login() Payload", payload)

        header = self.headers.copy()
        header["Content-Type"] = "application/x-www-form-urlencoded"

        response = requests.post(url, headers=header, data=payload)

        logging.debug(f"DEBUG status: {response.status_code}")
        logging.debug(f"DEBUG response {response.text}")

        if response.status_code != 200:
            logging.error(f"Error logging in to Homebase: {response.status_code} - {response.text}")
            return None
        
        logging.info("Successfully logged in to Homebase")
        return response.json()['data']['token']

    def get_patients(self, date_from, date_to):

        url = f"{self.base_url}/patients"
        params = {
            "from": date_from,
            "to": date_to
        }
        headers = {**self.headers, **{"Authorization": f"Bearer {self.token}", "accept": "application/json"}}
        response = requests.get(url, headers=headers, params=params)

        #print("DEBUG status:", response.status_code)
        #print("DEBUG response:", response.text)

        if response.status_code != 200:
            logging.error(f"Error fetching patients from Homebase: {response.status_code} - {response.text}")
            return []
        
        return response.json()['data']

    def get_patient_by_id(self, patient_id):

        url = f"{self.base_url}/patients/{patient_id}"
        headers = {**self.headers, **{"Authorization": f"Bearer {self.token}", "accept": "application/json"}}
        response = requests.get(url, headers=headers)
        #print("DEBUG status:", response.status_code)
        #print("DEBUG response:", response.text)
        if response.status_code != 200:
            logging.error(f"Error fetching patient {patient_id} from Homebase: {response.status_code} - {response.text}")
            return []
        patient_data = response.json()
        return patient_data

    def get_studies(self, date_from, date_to):

        url = f"{self.base_url}/studies"
        params = {
            "from": date_from,
            "to": date_to
        }
        headers = {**self.headers, **{"Authorization": f"Bearer {self.token}", "accept": "application/json"}}
        response = requests.get(url, headers=headers, params=params)
        #print("DEBUG status:", response.status_code)
        #print("DEBUG response:", response.text)
        if response.status_code != 200:
            logging.error(f"Error fetching studies from Homebase: {response.status_code} - {response.text}")
            return []
        
        #Filter studies to only those with status "Booked" or "Acuity Booking"
        studies = response.json()['data']
        studies = [study for study in studies if 'status' in study and study['status'] and study['status'].lower() in ['booked', 'acuity booking']]
        return studies
