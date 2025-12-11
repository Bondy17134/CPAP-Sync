import csv
import datetime
import logging
from datetime import datetime

class LoggingHelper:

    def log_to_csv(log_csv, audit_file, sale, myob_invoice_id,  status, message):
        if log_csv:
            with open(f"logs/{audit_file}", 'a', newline='') as csvfile:
                csvwriter = csv.writer(csvfile)
                csvwriter.writerow([datetime.now().strftime('%Y-%m-%d %H:%M:%S'), sale['id'], sale['receipt_number'], myob_invoice_id, status, message])

    def log_error(csv_audit_filename, sale, category, message):
        logging.error(f"Sale {sale.get('id')}, Receipt {sale.get('receipt_number')}, Category: {category} - {message}")
        with open(f"logs/{csv_audit_filename}", 'a', newline='') as csvfile:
            csvwriter = csv.writer(csvfile)
            csvwriter.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                sale.get('id'),
                sale.get('receipt_number'),
                category,
                message
            ])