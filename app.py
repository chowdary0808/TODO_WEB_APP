from flask import Flask
from dotenv import load_dotenv
import os

# Load key=value pairs from the local .env file into os.environ.
# Do this BEFORE importing weather_routes, so the API key is ready.
load_dotenv()

# Create the Flask application object. All routes hang off this.
app = Flask(__name__)

#Load SECRET_KEY from .env file
app.secret_key = os.getenv("SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("SECRET_KEY is not set")