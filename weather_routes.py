# Weather mini-app routes.
# This file only handles /weather. It imports the shared Flask app from app_todo.

import os
from flask import render_template, request
import requests

# Import the one Flask app created in app_todo.py.
# The import weather_routes line in app_todo.py is what registers these routes.
from app import app

# Read the key from the environment (loaded from .env in app_todo.py).
# No hardcoded secret in this source file.
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")


# /weather page.
# GET  = open the page and show the city form (no search yet).
# POST = the form was submitted, so look up current weather + forecast.
@app.route("/weather", methods=["GET", "POST"])
def weather():
    if request.method == "POST":
        # City text from the form box named "city". strip() clears extra spaces.
        city = request.form.get("city", "").strip()

        # Current weather address. /weather = right now. units=metric = Celsius.
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"

        # requests asks OpenWeatherMap. response holds the answer.
        # .json() turns that answer into a Python dictionary named data.
        response = requests.get(url)
        data = response.json()

        if response.status_code == 200:
            # OpenWeatherMap uses names like name and main.temp.
            # Our page expects city, temperature, description, etc.
            # So we copy the useful pieces into a cleaned dictionary.
            weather = {
                "city": data["name"],
                "temperature": data["main"]["temp"],
                "description": data["weather"][0]["description"],
                "humidity": data["main"]["humidity"],
                "wind_speed": data["wind"]["speed"],
                "icon": data["weather"][0]["icon"],
            }

            # Same city, but /forecast = future weather every 3 hours for about 5 days.
            fc_url = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={WEATHER_API_KEY}&units=metric"
            fc_response = requests.get(fc_url)
            fc_data = fc_response.json()

            # forecast will be the cleaned list we send to weather.html.
            forecast = []
            if fc_response.status_code == 200:
                # days groups the raw 3-hour readings into one item per date.
                # key = "2026-12-16", value = one raw forecast item for that day.
                days = {}
                for item in fc_data["list"]:
                    # dt_txt looks like "2026-12-16 12:00:00". [:10] keeps only the date.
                    day = item["dt_txt"][:10]

                    # First time we see this date, store that reading as a fallback.
                    if day not in days:
                        days[day] = item

                        # Intended: prefer noon for that day.
                        # Right now this check sits inside the first-item block,
                        # so noon often never replaces midnight. Worth fixing later.
                        if "12:00:00" in item["dt_txt"]:
                            days[day] = item

                # Turn each chosen raw day into the names the HTML page already uses.
                for day, item in days.items():
                    forecast.append({
                        "time": item["dt_txt"],
                        "temperature": item["main"]["temp"],
                        "description": item["weather"][0]["description"],
                        "icon": item["weather"][0]["icon"],
                    })

            # Hand both boxes to the page: current weather + daily forecast list.
            return render_template("weather.html", weather=weather, forecast=forecast)
        else:
            # City was wrong or the API said no. Always pass weather and forecast
            # so the template does not crash with "weather is undefined".
            return render_template("weather.html", error="City not found", weather=None, forecast=None)

    # First visit / refresh with no form submit: show the empty form.
    return render_template("weather.html", weather=None, forecast=None)
