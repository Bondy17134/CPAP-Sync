from classes.config import Config
from classes.api_client_homebase import HomebaseAPI

client = HomebaseAPI(Config())

# Login to Homebase API
def test_homebase_login():
    assert client.token is not None

# Fetch patients from Homebase API
def test_homebase_get_patients():
    patients = client.get_patients("2024-01-01", "2024-12-31")
    assert isinstance(patients, list)

# Fetch a patient by ID from Homebase API
def test_homebase_get_patient_by_id():
    patient = client.get_patient_by_id("00df47a7-2d40-474b-b622-039a55af08d1")
    assert patient is not None

# Fetch studies from Homebase API
def test_homebase_get_studies():
    studies = client.get_studies("2024-01-01", "2024-12-31")
    assert isinstance(studies, list)