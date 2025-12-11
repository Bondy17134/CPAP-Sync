"""
Quick test script to verify MYOB connection and basic functionality
Run this to ensure MYOB sync components are working
"""
import sys
import logging
from classes.config.myob_config import MYOBConfig
from classes.api_client_myob import MYOBAPI

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)


def test_myob_connection():
    """Test basic MYOB connection"""
    logger.info("=" * 80)
    logger.info("Testing MYOB Connection")
    logger.info("=" * 80)

    try:
        # Load config
        config = MYOBConfig()
        logger.info(f"✓ Config loaded successfully")
        logger.info(f"  MYOB URL: {config.lightspeed_myob_url}")
        logger.info(f"  MYOB Tenant: {config.myob_tenant}")

        # Create MYOB session
        myob_session = MYOBAPI(config)
        logger.info(f"✓ MYOB API client created")

        # Test login
        logger.info("Attempting to login to MYOB...")
        myob_session.login()
        logger.info("✓ Successfully logged into MYOB!")

        # Test logout
        logger.info("Attempting to logout from MYOB...")
        myob_session.logout()
        logger.info("✓ Successfully logged out from MYOB!")

        logger.info("=" * 80)
        logger.info("✓ ALL TESTS PASSED - MYOB Connection is working!")
        logger.info("=" * 80)
        return True

    except Exception as e:
        logger.error("=" * 80)
        logger.error(f"✗ TEST FAILED: {e}")
        logger.error("=" * 80)
        import traceback
        logger.error(traceback.format_exc())
        return False


def test_myob_inventory_lookup():
    """Test MYOB inventory lookup"""
    logger.info("=" * 80)
    logger.info("Testing MYOB Inventory Lookup")
    logger.info("=" * 80)

    try:
        config = MYOBConfig()
        myob_session = MYOBAPI(config)
        myob_session.login()

        # Test with a known SKU (you can change this to a real SKU from your system)
        test_sku = "AYOLITE"
        logger.info(f"Looking up SKU: {test_sku}")

        result = myob_session.get_inventory(test_sku)

        if result:
            logger.info(f"✓ Found SKU in MYOB: {result}")
        else:
            logger.warning(f"✗ SKU not found in MYOB: {test_sku}")

        myob_session.logout()

        logger.info("=" * 80)
        logger.info("✓ Inventory lookup test completed")
        logger.info("=" * 80)
        return True

    except Exception as e:
        logger.error("=" * 80)
        logger.error(f"✗ TEST FAILED: {e}")
        logger.error("=" * 80)
        import traceback
        logger.error(traceback.format_exc())
        return False


def test_config_helpers():
    """Test configuration helper methods"""
    logger.info("=" * 80)
    logger.info("Testing Configuration Helpers")
    logger.info("=" * 80)

    try:
        config = MYOBConfig()

        # Test date helpers
        date_from = config.get_default_date_from()
        date_to = config.get_default_date_to()
        logger.info(f"✓ Default date range: {date_from} to {date_to}")

        # Test file path helpers
        logs_dir = config.get_logs_dir()
        logger.info(f"✓ Logs directory: {logs_dir}")

        csv_path = config.get_csv_audit_path()
        logger.info(f"✓ CSV audit path: {csv_path}")

        # Test status constants
        logger.info(f"✓ Status constants available:")
        logger.info(f"  - SUCCESS: {config.Status.SUCCESS}")
        logger.info(f"  - ERROR: {config.Status.ERROR}")
        logger.info(f"  - SKIPPED: {config.Status.SKIPPED}")

        logger.info("=" * 80)
        logger.info("✓ Config helpers test passed")
        logger.info("=" * 80)
        return True

    except Exception as e:
        logger.error("=" * 80)
        logger.error(f"✗ TEST FAILED: {e}")
        logger.error("=" * 80)
        import traceback
        logger.error(traceback.format_exc())
        return False


def test_branch_mapper():
    """Test branch to warehouse mapping"""
    logger.info("=" * 80)
    logger.info("Testing Branch Mapper")
    logger.info("=" * 80)

    try:
        from utils.mappers.branch_mapper import BranchMapper

        # Test a few known branches
        test_branches = ["QGOL", "ONLI", "HEAD", "SADE"]

        for branch in test_branches:
            warehouse = BranchMapper.map_branch_to_warehouse(branch)
            if warehouse:
                logger.info(f"✓ {branch} → {warehouse}")
            else:
                logger.warning(f"✗ Branch {branch} not found in mapping")

        logger.info("=" * 80)
        logger.info("✓ Branch mapper test completed")
        logger.info("=" * 80)
        return True

    except Exception as e:
        logger.error("=" * 80)
        logger.error(f"✗ TEST FAILED: {e}")
        logger.error("=" * 80)
        import traceback
        logger.error(traceback.format_exc())
        return False


def main():
    """Run all tests"""
    logger.info("\n" + "=" * 80)
    logger.info("MYOB SYNC COMPONENT TESTS")
    logger.info("=" * 80 + "\n")

    results = []

    # Test 1: Config helpers
    results.append(("Config Helpers", test_config_helpers()))

    # Test 2: Branch mapper
    results.append(("Branch Mapper", test_branch_mapper()))

    # Test 3: MYOB connection
    results.append(("MYOB Connection", test_myob_connection()))

    # Test 4: Inventory lookup (optional - requires valid SKU)
    # results.append(("Inventory Lookup", test_myob_inventory_lookup()))

    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("TEST SUMMARY")
    logger.info("=" * 80)

    for test_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        logger.info(f"{status} - {test_name}")

    total_passed = sum(1 for _, passed in results if passed)
    total_tests = len(results)

    logger.info("=" * 80)
    logger.info(f"Results: {total_passed}/{total_tests} tests passed")
    logger.info("=" * 80 + "\n")

    return all(passed for _, passed in results)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
