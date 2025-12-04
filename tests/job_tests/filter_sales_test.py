from jobs.sync_sales import SyncSales

def test_filter_sales():
    filter_sales_instance = SyncSales()

    print("\n" + "="*60)
    print("TESTING REFACTORED FILTERING JOBS (Domain-Separated)")
    print("="*60)

    # Test 1: Filter CPAP Machines
    print("\n[1/4] Testing filter_cpap_machines()...")
    cpap_machine_sales = filter_sales_instance.filter_cpap_machines()
    assert isinstance(cpap_machine_sales, list)
    print(f"[OK] CPAP Machines: Found {len(cpap_machine_sales)} sales")

    # Test 2: Filter CPAP Trials
    print("\n[2/4] Testing filter_cpap_trials()...")
    cpap_trial_sales = filter_sales_instance.filter_cpap_trials()
    assert isinstance(cpap_trial_sales, list)
    print(f"[OK] CPAP Trials: Found {len(cpap_trial_sales)} sales")

    # Test 3: Filter Post Study Consults
    print("\n[3/4] Testing filter_post_study_consults()...")
    consult_sales = filter_sales_instance.filter_post_study_consults()
    assert isinstance(consult_sales, list)
    print(f"[OK] Post Study Consults: Found {len(consult_sales)} sales")

    # Test 4: Filter Sleep Studies
    print("\n[4/4] Testing filter_sleep_studies()...")
    sleep_study_sales = filter_sales_instance.filter_sleep_studies()
    assert isinstance(sleep_study_sales, list)
    print(f"[OK] Sleep Studies: Found {len(sleep_study_sales)} sales")

    print("\n" + "="*60)
    print("ALL REFACTORED TESTS PASSED!")
    print("="*60)
    print(f"\nSummary:")
    print(f"  - CPAP Machines: {len(cpap_machine_sales)} sales")
    print(f"  - CPAP Trials: {len(cpap_trial_sales)} sales")
    print(f"  - Post Study Consults: {len(consult_sales)} sales")
    print(f"  - Sleep Studies: {len(sleep_study_sales)} sales")
    print(f"  - Total: {len(cpap_machine_sales) + len(cpap_trial_sales) + len(consult_sales) + len(sleep_study_sales)} sales processed")

if __name__ == "__main__":
    test_filter_sales()