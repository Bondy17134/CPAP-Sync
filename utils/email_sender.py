from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import os
import smtplib

class EmailSender:
    def send_email(username, password, from_, to, subject, body, attachments=[]):
        # Setup the MIME
        message = MIMEMultipart()
        message["From"] = from_
        message["To"] = to
        message["Subject"] = subject

        # Attach the body with the msg instance
        message.attach(MIMEText(body, 'plain'))

        # Attach each file
        for file in attachments:
            with open(file, "rb") as attachment:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(attachment.read())
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename= {os.path.basename(file)}",
                )
                message.attach(part)

        # Send the email
        try:
            server = smtplib.SMTP('email-smtp.us-east-1.amazonaws.com', 587)
            server.starttls()
            server.login(username, password)
            server.sendmail(from_, to, message.as_string())
            server.quit()
            print("Email sent successfully!")
        except Exception as e:
            print(f"Failed to send email: {str(e)}")
            