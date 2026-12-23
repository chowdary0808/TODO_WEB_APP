# Main entry file for the project.
# This file creates the Flask app, loads the route modules, and starts the server.
#
# Split layout:
#   db.py             -> database connection
#   app_routes.py     -> "/" launcher page
#   weather_routes.py -> /weather
#   todo_routes.py    -> /todos, /checked, /delete, /update
#   .env              -> secrets like WEATHER_API_KEY (not committed)
#
# Run the app the same way as before:
#   python app_todo.py
import threading
import time
import os
from datetime import datetime, timedelta
from send_due_reminders import send_due_reminders


# Import route modules AFTER app exists.
# Each module does: from app_todo import app
# and then @app.route(...). Those imports register the pages.
from app import app
from db import init_db
import app_routes
import weather_routes
import todo_routes

# Initialize the database.
init_db()

def start_daily_reminder():
    # keep checking the clock in the background.
    # Last_sent_date stops a second email during the same time.
    last_sent_date = None

    while True:
        now = datetime.now()

        # 11:10 AM, and we have not already sent today.
        if now.hour == 11 and now.minute == 10 and last_sent_date != now.date():
            try: 
                send_due_reminders()
                last_sent_date = now.date()
            except Exception as e:
                # Do not crash the website if gmail fails.
                print(f"Error sending reminders: {e}")
            
        #check again in 20 seconds.
        time.sleep(20)


def should_start_scheduler():
    # Debug mode starts two processes.
    # WERKZEUG_RUN_MAIN=true only in the real app process.

    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        return True
    # If debug is off, there is only one process.
    if not app.debug:
        return True
    return False

# Start the local server only when this file is run directly: python app_todo.py
# If another file imports app_todo, the server does not start by itself.
if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        #daemon=True means this background loop stops when Flask stops.
        thread = threading.Thread(target=start_daily_reminder, daemon=True)
        thread.start()
        print("Background reminder thread started. It sends emails at 11:10 AM every day.")

    app.run(debug=True)
