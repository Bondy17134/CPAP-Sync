from jobs.get_lightspeed_sales_to_klaviyo import GetLightspeedSales
from jobs.filter_sales import FilterSales

def main():
    lightspeed_sales_fetcher = GetLightspeedSales()
    filter_sales_instance = FilterSales()

    # Test get sales from : Lightspeed
    fetch_sales_from_lightspeed = lightspeed_sales_fetcher.fetch_sales("2025-08-20", "2025-08-24")
    print(f"Fetched Sales from Lightspeed in main(): {fetch_sales_from_lightspeed}")

    # Test filter sales 
    filtered_sales = filter_sales_instance.filter_sales_by_product()
    print(f"Filtered Sales in main(): {filtered_sales}")

if __name__ == "__main__":
    main()