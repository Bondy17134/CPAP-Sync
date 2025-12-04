from jobs.get_lightspeed_sales_to_klaviyo import GetLightspeedSales
from jobs.sync_sales import SyncSales
from jobs.sync_homebase import SyncHomebase

def main():
    lightspeed_sales_fetcher = GetLightspeedSales()
    filter_sales_instance = SyncSales()
    homebase_job = SyncHomebase()

    # Test get sales from : Lightspeed
    fetch_sales_from_lightspeed = lightspeed_sales_fetcher.fetch_sales("2025-08-20", "2025-08-21")
    print(f"Fetched Sales from Lightspeed in main(): {fetch_sales_from_lightspeed}")

    print("\n" + "="*60)
    print("RUNNING INDIVIDUAL JOBS")
    print("="*60)

    # Run each filtering job individually
    # You can comment out any jobs you don't want to run

    
    print(filter_sales_instance.filter_cpap_machines())

    #print(filter_sales_instance.filter_cpap_trials())

    #print(filter_sales_instance.filter_post_study_consults())

    #print(filter_sales_instance.filter_sleep_studies())

    #print(homebase_job.process_homebase_sync("2025-01-01", "2025-01-31"))




if __name__ == "__main__":
    main()