from classes.api_client_lightspeed import LightspeedAPI
from classes.config.klaviyo_config import KlaviyoConfig

class GetLightspeedSales:


    def __init__(self):
        self.lightspeed = LightspeedAPI(KlaviyoConfig())
        self.customer_groups = self.lightspeed.get_customer_groups()
        self.register = self.lightspeed.get_registers()
        self.date_to = ""
        self.date_from = ""   

    def fetch_sales(self, start_date, end_date):
        sales = self.lightspeed.get_sales(start_date, end_date)
        return sales