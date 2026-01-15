"""
Domain Module: Invoice Poster
Handles posting invoices from Lightspeed to MYOB with idempotency tracking
"""

import logging
from utils.logging import LoggingSetup
from utils.decorator import myob_operation_delay
from utils.mappers.sale_mapper import SaleMapper
from utils.mappers.payment_mapper import PaymentMapper

logger = logging.getLogger(__name__)


class InvoicePoster:
    """
    Domain module for posting invoices to MYOB with full idempotency

    Responsibilities:
    - Check if invoice already exists (Supabase tracking)
    - Validate customer exists/create in MYOB
    - Validate product SKUs exist
    - Map Lightspeed sale to MYOB invoice format
    - Post invoice and release it
    - Post associated payments
    - Track status in Supabase
    """

    def __init__(self, myob_api, lightspeed_api, supabase_tracker):
        """
        Initialize InvoicePoster with required API clients

        Args:
            myob_api: MYOBAPI instance
            lightspeed_api: LightspeedAPI instance
            supabase_tracker: MYOBSyncTracker instance
        """
        self.myob = myob_api
        self.ls = lightspeed_api
        self.tracker = supabase_tracker
        self.sale_mapper = SaleMapper()

    def post_invoice_with_tracking(self, sale, customer, products, registers, customer_groups):
        """
        Post a single invoice to MYOB with full tracking

        Args:
            sale: Lightspeed sale dict
            customer: Customer dict from Lightspeed
            products: Product lookup dict {product_id: product}
            registers: Register lookup dict {register_id: register}
            customer_groups: Customer groups list

        Returns:
            tuple: (success: bool, message: str, myob_invoice_id: str or None)
        """
        sale_id = sale['id']
        receipt_number = sale['receipt_number']

        try:
            # Step 1: Check Supabase tracking - has this been processed already?
            tracking_record = self.tracker.get_sync_status(sale_id)

            if tracking_record and tracking_record.get('status') == 'SUCCESS':
                logger.info(f"Sale {sale_id} already synced to MYOB (tracking DB), skipping")
                return (False, f"Already synced: {tracking_record.get('target_ref', 'unknown')}", tracking_record.get('target_ref'))

            # Step 2: Double-check MYOB directly (in case tracking is out of sync)
            myob_invoice_id, invoice_total, myob_guid = self.myob.get_invoice_by_id(sale_id)
            if myob_invoice_id:
                logger.info(f"Sale {sale_id} already exists in MYOB as {myob_invoice_id}")
                # Update tracking to reflect reality
                self.tracker.mark_invoice_success(
                    sale_id=sale_id,
                    myob_invoice_ref=myob_invoice_id
                )
                return (False, f"Already exists in MYOB: {myob_invoice_id}", myob_invoice_id)

            # Step 3: Mark as PENDING in tracking
            self.tracker.mark_invoice_pending(sale_id)

            # Step 4: Validate customer
            if not customer.get('customer_code'):
                error_msg = 'Missing or invalid customer code'
                self.tracker.mark_failure(
                    job_type='invoice_sync',
                    source='lightspeed',
                    external_id=sale_id,
                    error_message=error_msg
                )
                return (False, error_msg, None)

            # Step 5: Get branch
            branch = self.ls.get_branch(sale, registers, customer)
            if not branch:
                error_msg = f"Could not determine branch for register {sale.get('register_id')}"
                self.tracker.mark_failure(
                    job_type='invoice_sync',
                    source='lightspeed',
                    external_id=sale_id,
                    error_message=error_msg
                )
                return (False, error_msg, None)

            # Step 6: Ensure customer exists in MYOB
            myob_customer_id, myob_customer_guid = self.myob.get_customer_id(customer)

            if not myob_customer_id:
                logger.info(f"Customer {customer['customer_code']} not in MYOB, creating...")
                myob_customer_id, myob_customer_guid = self.myob.create_customer(customer, customer_groups)

                if not myob_customer_id:
                    error_msg = 'Failed to create customer in MYOB'
                    self.tracker.mark_failure(
                        job_type='invoice_sync',
                        source='lightspeed',
                        external_id=sale_id,
                        error_message=error_msg
                    )
                    return (False, error_msg, None)

            # Step 7: Handle special case - Patient Notes (activities, not invoices)
            if len(sale['line_items']) == 1:
                product = products[sale['line_items'][0]['product_id']]
                if product['sku'] == "PATIENTNOTES":
                    logger.info(f"Sale {sale_id} is a patient note, creating activity")
                    patient_notes = self.myob.get_patient_note_guids(myob_customer_guid)

                    if sale_id in patient_notes:
                        self.tracker.mark_invoice_success(
                            sale_id=sale_id,
                            myob_invoice_ref='PATIENT_NOTE_EXISTS'
                        )
                        return (True, 'Patient note already exists', 'PATIENT_NOTE_EXISTS')
                    else:
                        response = self.myob.create_patient_note(myob_customer_guid, myob_customer_id, sale)
                        if response.status_code == 200:
                            self.tracker.mark_success(
                                job_type='invoice_sync',
                                source='lightspeed',
                                external_id=sale_id,
                                target_ref='PATIENT_NOTE_CREATED'
                            )
                            return (True, 'Patient note created', 'PATIENT_NOTE_CREATED')
                        else:
                            error_msg = f"Failed to create patient note: {response.status_code}"
                            self.tracker.mark_failure(
                                job_type='invoice_sync',
                                source='lightspeed',
                                external_id=sale_id,
                                error_message=error_msg
                            )
                            return (False, error_msg, None)

            # Step 8: Validate all products exist in MYOB
            for line_item in sale['line_items']:
                product = products[line_item['product_id']]
                myob_sku = self.myob.get_inventory(product['sku'])

                if not myob_sku:
                    error_msg = f"Product SKU {product['sku']} not found in MYOB"
                    self.tracker.mark_failure(
                        job_type='invoice_sync',
                        source='lightspeed',
                        external_id=sale_id,
                        error_message=error_msg
                    )
                    return (False, error_msg, None)

                # Cache the SKU mapping for future use
                line_item['myob_sku'] = myob_sku
                self.myob.add_product_cache(product, myob_sku)

            # Step 9: Map Lightspeed sale to MYOB invoice payload
            myob_payload = self.sale_mapper.map_lightspeed_sale_to_myob(
                sale=sale,
                myob_customer_id=myob_customer_id,
                branch=branch,
                products=products,
                registers=registers,
                lightspeed_api=self.ls,
                myob_session=self.myob
            )

            # Step 10: Post invoice to MYOB
            sale_order_id, sale_guid = self.myob.post_invoice(myob_payload, sale)

            if not sale_order_id:
                error_msg = 'Failed to create invoice in MYOB'
                self.tracker.mark_failure(
                    job_type='invoice_sync',
                    source='lightspeed',
                    external_id=sale_id,
                    error_message=error_msg
                )
                return (False, error_msg, None)

            # Step 11: Release the invoice (makes it visible/finalized in MYOB)
            myob_operation_delay()  # Prevent rate limiting
            self.myob.release_invoice(sale_guid)

            # Step 12: Post payments
            payments = PaymentMapper.consolidate_payments(sale)
            payment_count = 0

            for payment in payments:
                myob_operation_delay()  # Rate limit protection
                payment_guid = self.myob.post_payment(
                    sale_id=sale_order_id,
                    branch=branch,
                    customer_id=myob_customer_id,
                    payment=payment,
                    sale_type=myob_payload['Type']['value']
                )

                if payment_guid:
                    myob_operation_delay()
                    self.myob.release_payment(payment_guid)
                    payment_count += 1

            # Step 13: Mark success in tracking
            self.tracker.mark_invoice_success(
                sale_id=sale_id,
                myob_invoice_ref=sale_order_id
            )

            success_msg = f"Invoice {sale_order_id} posted with {payment_count} payment(s)"
            logger.info(f"Successfully posted sale {sale_id}: {success_msg}")

            return (True, success_msg, sale_order_id)

        except Exception as e:
            error_msg = f"Exception: {str(e)}"
            logger.error(f"Error posting invoice for sale {sale_id}: {e}", exc_info=True)

            # Mark failure in tracking
            self.tracker.mark_invoice_failed(
                sale_id=sale_id,
                error_message=error_msg
            )

            return (False, error_msg, None)

    def post_invoices_batch(self, sales, customers, products, registers, customer_groups):
        """
        Post multiple invoices with tracking and summary

        Args:
            sales: List of Lightspeed sales
            customers: Dict of customers {customer_id: customer}
            products: Dict of products {product_id: product}
            registers: Dict of registers {register_id: register}
            customer_groups: List of customer groups

        Returns:
            dict: Summary with success/error/skip counts and details
        """
        results = {
            'success': [],
            'errors': [],
            'skipped': [],
            'success_count': 0,
            'error_count': 0,
            'skip_count': 0
        }

        total = len(sales)
        logger.info(f"Starting batch invoice posting for {total} sales")

        for index, sale in enumerate(sales, 1):
            sale_id = sale['id']
            receipt_number = sale['receipt_number']
            customer = customers.get(sale['customer_id'])

            if not customer:
                logger.error(f"Customer {sale['customer_id']} not found for sale {sale_id}")
                results['errors'].append({
                    'sale_id': sale_id,
                    'receipt_number': receipt_number,
                    'error': 'Customer not found'
                })
                results['error_count'] += 1
                continue

            logger.info(f"Processing sale {sale_id} - {receipt_number} ({index}/{total})")

            success, message, myob_invoice_id = self.post_invoice_with_tracking(
                sale=sale,
                customer=customer,
                products=products,
                registers=registers,
                customer_groups=customer_groups
            )

            if success:
                results['success'].append({
                    'sale_id': sale_id,
                    'receipt_number': receipt_number,
                    'myob_invoice_id': myob_invoice_id,
                    'message': message
                })
                results['success_count'] += 1
            elif myob_invoice_id:  # Already exists
                results['skipped'].append({
                    'sale_id': sale_id,
                    'receipt_number': receipt_number,
                    'myob_invoice_id': myob_invoice_id,
                    'message': message
                })
                results['skip_count'] += 1
            else:  # Error
                results['errors'].append({
                    'sale_id': sale_id,
                    'receipt_number': receipt_number,
                    'error': message
                })
                results['error_count'] += 1

        logger.info(
            f"Batch complete: {results['success_count']} success, "
            f"{results['skip_count']} skipped, {results['error_count']} errors"
        )

        return results
