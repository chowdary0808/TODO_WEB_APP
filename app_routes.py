# Launcher / front-door routes.
# "/" only shows the list of mini-apps. No database. No weather API.

from flask import render_template

from app import app


# Front door of the whole project.
# "/" only shows the app list.
@app.route("/", methods=["GET"])
def apps():
    # render_template looks in the templates folder.
    # File name must match exactly: app.html
    return render_template("app.html")
