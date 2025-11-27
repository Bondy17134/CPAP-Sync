from jobs.filter_sales import FilterSales

def test_filter_sales():
    filter_sales_instance = FilterSales()

    # Test filter sales by product
    filtered_sales = filter_sales_instance.filter_sales_by_product()
    assert isinstance(filtered_sales, list)