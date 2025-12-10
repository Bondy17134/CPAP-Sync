"""
Test script to verify product configs can be loaded from Supabase
"""
from utils.constants import SUPABASE_URL, SUPABASE_API_KEY
from classes.tracking_supabase import SupabaseTrackingDB
from jobs.domains.sales_filter import SalesFilter

def test_product_configs():
    print("=" * 60)
    print("Testing Product Configs from Supabase")
    print("=" * 60)

    # Initialize Supabase client
    tracking_db = SupabaseTrackingDB(SUPABASE_URL, SUPABASE_API_KEY)

    print("\n1. Testing hardcoded configs...")
    sales_filter_hardcoded = SalesFilter(config_source='hardcoded')
    print(f"   [OK] Loaded {len(sales_filter_hardcoded.configs)} hardcoded configs")
    for config_type in sales_filter_hardcoded.configs.keys():
        print(f"   - {config_type}")

    print("\n2. Testing Supabase configs...")
    try:
        sales_filter_supabase = SalesFilter(
            config_source='supabase',
            supabase_client=tracking_db.supabase
        )
        print(f"   [OK] Loaded {len(sales_filter_supabase.configs)} configs from Supabase")

        for config_type, config in sales_filter_supabase.configs.items():
            print(f"\n   {config_type}:")
            print(f"   - Event: {config['event_name']}")
            print(f"   - Category: {config['category_name']}")
            print(f"   - SKUs: {len(config['skus'])} items")

    except Exception as e:
        print(f"   [ERROR] Failed to load from Supabase: {e}")
        return

    print("\n3. Comparing configs...")
    hardcoded_keys = set(sales_filter_hardcoded.configs.keys())
    supabase_keys = set(sales_filter_supabase.configs.keys())

    if hardcoded_keys == supabase_keys:
        print("   [OK] Both configs have the same sync types")
    else:
        print(f"   [WARNING] Configs differ!")
        print(f"   - Only in hardcoded: {hardcoded_keys - supabase_keys}")
        print(f"   - Only in Supabase: {supabase_keys - hardcoded_keys}")

    # Compare SKU counts
    for key in hardcoded_keys & supabase_keys:
        h_count = len(sales_filter_hardcoded.configs[key]['skus'])
        s_count = len(sales_filter_supabase.configs[key]['skus'])
        if h_count == s_count:
            print(f"   [OK] {key}: {s_count} SKUs match")
        else:
            print(f"   [WARNING] {key}: hardcoded={h_count}, supabase={s_count}")

    print("\n" + "=" * 60)
    print("Test Complete!")
    print("=" * 60)

if __name__ == "__main__":
    test_product_configs()
