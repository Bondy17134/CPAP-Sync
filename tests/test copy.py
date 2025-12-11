from classes.api_client_klaviyo import KlaviyoAPI
#from classes.api_client_lightspeed import LightspeedAPI
from klaviyo_config import Config
#from classes.db
from classes.api_client_homebase import HomebaseAPI
#from classes.term_colour import TermColour

#from jobs.add_event 
#from jobs.create_customer 
#from jobs.fetch_lightspeed_sales
#from jobs.filter_sales 
#from jobs.remove_customer


def main():

    """
    API HOMEBASE TESTS
    """
    homebase = HomebaseAPI(Config())
    # Test login
    token = homebase.login()
    print(f"Login Token from main(): {token}")
    # Test fetch the patients
    patients = homebase.get_patients("2024-01-01", "2024-12-31")
    print(f"Patients from main(): {patients}")
    # Test fetch a patient by ID
    id_patient = homebase.get_patient_by_id("00df47a7-2d40-474b-b622-039a55af08d1")
    print(f"Patient by ID from main(): {id_patient}")
    # Test fetch the studies
    studies = homebase.get_studies("2024-01-01", "2024-12-31")
    print(f"Studies from main(): {studies}")

    """
    API KLAVIYO TESTS
    """
    klaviyo = KlaviyoAPI(Config())
    # Test create profile
    profile = klaviyo.create_profile(
        email="kunanon@2gen.com.au",
        first_name="Kunanon",
        last_name="Thoonsap",
        phone="0412 345 678",
        mobile=None,
        customer_code="CUST12345",
        address="123 Test St, Testville, QLD 4210",
        dob="1990-01-01",
        customer_group="Retail",
        company_name="CPAP Direct",
        source="Lightspeed",
    )
    print(f"Klaviyo Profile from main(): {profile}")

    # Test create event
    create_event = klaviyo.create_event({
        
    })        

if __name__ == "__main__":
    main()