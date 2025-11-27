from classes.api_client_klaviyo import KlaviyoAPI
#from classes.api_client_lightspeed import LightspeedAPI
from classes.config import Config
#from classes.db
from classes.api_client_homebase import HomebaseAPI
#from classes.term_colour import TermColour

#from jobs.add_event 
#from jobs.create_customer 
#from jobs.fetch_lightspeed_sales
#from jobs.filter_sales 
#from jobs.remove_customer

"""
API HOMEBASE TESTS
"""
def main():
    homebase = HomebaseAPI(Config())

    # Test login
    token = homebase.login()
    print(f"Login Token from main(): {token}")
    # Test fetch the patients
    patients = homebase.get_patients("2024-01-01", "2024-12-31")
    print(f"Patients from main(): {patients}")

if __name__ == "__main__":
    main()