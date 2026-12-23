# Send one reminder email listing incomplete todos that are due today or overdue.
# Run from the Todo app folder:
#   python send_due_reminders.py

import os
import smtplib
from datetime import date
from email.message import EmailMessage
from dotenv import load_dotenv
from db import get_db_connection


def send_due_reminders():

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
        raise RuntimeError("Mail settings are missing. check the MAIL_ lines in .env")

    # Today's loacl date as text, like "2026-12-21"
    today_str = date.today().isoformat()


    # Connect to the database and get all incomplete todos due today or overdue.
    conn = get_db_connection()
    if conn is None:
        raise RuntimeError("Failed to connect to the database")

    # Completed  = 0 means not done.
    # due_date <= today means due today or already overdue.

    rows = conn.execute(
        """ SELECT title, due_date FROM todos WHERE completed = 0 AND due_date <= ? ORDER BY due_date ASC""", (today_str,),
    ).fetchall()

    # Close the database connection.
    conn.close()

    # Build the email body from the matching rows.
    if rows:
        lines=["These tasks are due today or overdue:", ""]
        for row in rows:
            lines.append(f"- {row['title']} (due {row['due_date']})")
        body = "\n".join(lines)
    else:
        body = "No tasks are due today or overdue."

    message = EmailMessage()
    message["From"] = mail_from
    message["To"] = mail_to
    message["Subject"] = "Todo remainder: due today or overdue"
    message.set_content(body)


    with smtplib.SMTP(mail_server, mail_port) as server:
        server.starttls()
        server.login(mail_username, mail_password)
        server.send_message(message)

    print("Reminder email sent to. Check your inbox:", mail_to)
    print("Body:", body)
    return body

# This block runs only when YOU start this file:
#   python send_due_reminders.py
# It does NOT run when another file does: from send_due_reminders import send_due_reminders
if __name__ == "__main__":
    send_due_reminders()