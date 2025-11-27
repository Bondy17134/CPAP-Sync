from classes.api_client_klaviyo import KlaviyoAPI
from classes.config import Config

klaviyo = KlaviyoAPI(Config())

# Get profiles from Klaviyo API
def test_klaviyo_get_profiles():
    profile = klaviyo.get_profiles()
    assert 'data' in profile

# Get all profiles from Klaviyo API
def test_klaviyo_get_all_profiles():
    profiles = klaviyo.get_all_profiles()
    assert isinstance(profiles, list)

# Get profile by URL from Klaviyo API
def test_klaviyo_get_by_url():
    url = f"{klaviyo.base_url}/profiles"
    profile = klaviyo.get_by_url(url)
    assert 'data' in profile

# Get profile by email from Klaviyo API
def test_klaviyo_get_profile_by_email():
    email = "salsarinas31@gmail.com"
    email_profile = klaviyo.get_profile_by_email(email)
    assert email_profile is not None

# Create profile in Klaviyo API
def test_klaviyo_create_profile():
    added_profile = klaviyo.create_profile(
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
    assert (added_profile is None) or ("id" in added_profile)

# Create event in Klaviyo API
def test_klaviyo_create_event():
    event_data = {
        "data": {
            "type": "event",
            "attributes": {
                "metric": "Test Event",
                "value": 1,
                "properties": {"tester": "Kunanon"},
                "profile": {"email": "kunanon+eventtest@2gen.com.au"},
            },
        },
    }
    result = klaviyo.create_event(event_data)

    assert result in (True, None)

def create_test_profile():
    result = klaviyo.create_profile(
        email="kunanon+listtest@2gen.com.au",
        first_name="Kunanon",
        last_name="Thoonsap",
        phone="0412345678",
        mobile=None,
        customer_code="LIST-TEST-001",
        address="123 Test St, Testville, QLD 4210",
        dob="1990-01-01",
        customer_group="Retail",
        company_name="CPAP Direct",
        source="Lightspeed",
    )
    if result is None:
        existing = klaviyo.get_profile_by_email("kunanon+listtest@2gen.com.au")
        return existing["data"]["id"]
    return result["data"]["id"]
