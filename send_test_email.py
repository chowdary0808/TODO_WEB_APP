#one-time test send email using the values in .env.
# Run from the Todo app folder: python templates/send_test_email.py
# python send_test_email.py



import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv


# Read .env into os.environ, the same way app.py does.
load_dotenv()

# pull the mail settings out of the env.
# If a name is missing, os.getenv returns None.
mail_server = os.getenv("MAIL_SERVER")
mail_port = os.getenv("MAIL_PORT")
mail_username = os.getenv("MAIL_USERNAME")
mail_password = os.getenv("MAIL_PASSWORD")
mail_from = os.getenv("MAIL_FROM")
mail_to = os.getenv("MAIL_TO")


# Stop early with a clear message if .env is incomplete.
if not all([mail_server, mail_port, mail_username, mail_password, mail_from, mail_to]):
    raise RuntimeError("Mail settings are missing. Check the MAIL_lines in .env")


# Build the email: Who it is from , who it is to, subject, and body.
message = EmailMessage()
message["From"] = mail_from
message["To"] = mail_to
message["Subject"] = "Test Email from Flask"
message.set_content("This is a test email from Flask Todo app")

# Connect to Gmail, encrypt the connection, log in, send, then close.
with smtplib.SMTP(mail_server, mail_port) as server:
    server.starttls() # turns on TLS encryption.
    server.login(mail_username, mail_password)
    server.send_message(message)

print("Test email sent. Check the inbox for", mail_to)
