from classes.api_client_homebase import HomebaseAPI

class HomebaseRetriever:
    def __init__(self, config):
        self.api = HomebaseAPI(config)

    def get_patients(self, date_from, date_to):
        return self.api.get_patients(date_from, date_to)