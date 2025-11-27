from classes.api_client_lightspeed import LightspeedAPI
from classes.config import Config

lightspeed = LightspeedAPI(Config())

# Get sales from Lightspeed API
def test_lightspeed_get_sales():
    sales = lightspeed.get_sales("2024-01-01", "2024-01-31")
    assert isinstance(sales, list)