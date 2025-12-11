import decimal
import logging

class PaymentMapper:
    def consolidate_payments(sale, shopify_api=None):
        """
        Consolidate payment methods for a sale.
        Note: Shopify sales are filtered out in fetch_sales, so shopify_api is not used.
        """
        payments = sale['payments']


        negative_payments = [payment for payment in payments if payment['amount'] < 0 and (payment['name'].strip() == "Cash" or payment['name'].strip() == "Refund EFTPOS" or payment['name'].strip() == "Refund PayPal")]
        if negative_payments:
            logging.info(f"Found {len(negative_payments)} negative payments")
            
            #Consolidate all Cash Payments
            cash_payments = [payment for payment in payments if payment['name'].strip() == "Cash"]
            if cash_payments:
                total = decimal.Decimal(0)
                for cash_payment in cash_payments:
                    total += decimal.Decimal(cash_payment['amount'])
                    payments.remove(cash_payment)

                payments.append({
                    "amount": float(total),
                    "payment_date": cash_payments[0]['payment_date'],
                    "id": cash_payments[0]['id'],
                    "name": "Cash"
                })
            refund_eftpos = [payment for payment in payments if payment['name'] == "Refund EFTPOS"]
            if refund_eftpos:
                eftpos_payments = [payment for payment in payments if "EFTPOS" in payment['name']]
                total = decimal.Decimal(0)
                for eftpos_payment in eftpos_payments:
                    total += decimal.Decimal(eftpos_payment['amount'])
                    payments.remove(eftpos_payment)
                payments.append({
                    "amount": float(total),
                    "payment_date": eftpos_payments[0]['payment_date'],
                    "id": eftpos_payments[0]['id'],
                    "name": "EFTPOS"
                })



            refund_paypal = [payment for payment in payments if payment['name'] == "Refund PayPal"]
            if refund_paypal:
                paypal_payments = [payment for payment in payments if "paypal" in payment['name'].lower()]
                total = decimal.Decimal(0)
                for paypal_payment in paypal_payments:
                    total += decimal.Decimal(paypal_payment['amount'])
                    payments.remove(paypal_payment)
                payments.append({
                    "amount": float(total),
                    "payment_date": paypal_payments[0]['payment_date'],
                    "id": paypal_payments[0]['id'],
                    "name": "PayPal"
                })
        return payments