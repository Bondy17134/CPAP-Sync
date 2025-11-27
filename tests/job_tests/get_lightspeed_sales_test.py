from jobs.get_lightspeed_sales_to_klaviyo import GetLightspeedSales

def test_get_lightspeed_sales():
    lightspeed_sales_fetcher = GetLightspeedSales()

    # Test get sales from : Lightspeed
    sales = lightspeed_sales_fetcher.fetch_sales("2025-08-20", "2025-08-24")
    assert isinstance(sales, list)