# Todo mini-app routes.
# Handles /todos plus checked / delete / update.
# Database access comes from db.py. The Flask app comes from app_todo.py.

from flask import redirect, url_for, render_template, request, flash
import sqlite3
from datetime import date, datetime

from app import app
from db import get_db_connection


def due_text(due_date):
    # due_date may be "2026-12-15" or an older value with a time after the date.
    # [:10] keeps only YYYY-MM-DD.
    # strptime reads that text as a date. "%Y-%m-%d" means year-month-day.
    due = datetime.strptime(due_date[:10], "%Y-%m-%d").date()

    # Subtracting two dates gives how many days apart they are.
    # Positive = due in the future. 0 = today. Negative = already late.
    days = (due - date.today()).days

    if days < 0:
        # -days turns a negative number into a positive count: -2 becomes 2.
        return f"Overdue by {-days} days"
    if days == 0:
        return "Due today"
    if days == 1:
        return "Due tomorrow"
    return f"Due in {days} days"

def todos_redirect():
    # After Complete/Delete/Update, redirect to the todo page so refresh does not repeat the action.
    #request.form is used because those buttons POST.
    # request.args is used id the values came from the URL instead.
    todo_filter = request.form.get("filter") or request.args.get("filter", "all")
    q = request.form.get("q") or request.args.get("q", "")
    priority_filter = request.form.get("priority_filter") or request.args.get("priority", "")
    return redirect(url_for("todos", filter=todo_filter, q=q, priority=priority_filter))

def get_todo_counts(conn, q="", priority_filter=""):
    # This function asks SQLite for 4 numbers: all, active, completed, overdue.
    #COUNT(*) means: count how many rows match the rule:

    # Today's date as text, like "2026-12-17".
    # Overdue uses this so python and SQL compare the same local day.
    today_str = date.today().isoformat()

    # Extra SQL used by evert count, so LOW / Search shirk the numbers too.
    extra_sql = ""
    extra_params = []
    if q:
        extra_sql += " AND title LIKE ?"
        extra_params.append(f"%{q}%")
    if priority_filter in ("low", "medium", "high"):
        extra_sql += " AND priority = ?"
        extra_params.append(priority_filter)


    # Count every row in the todos table. NO WHERE means every task.
    # fetchone() gets the one result row. [0] takes the number out  of that row.
    all_count = conn.execute("SELECT COUNT(*) FROM todos WHERE 1=1" + extra_sql, extra_params,).fetchone()[0]

    # Count only unfinished tasks. completed = 0 means not done.
    active_count = conn.execute(
        "SELECT COUNT(*) FROM todos WHERE completed = 0" + extra_sql, extra_params,
    ).fetchone()[0]
    # Count only completed tasks. completed = 1 means done.
    completed_count = conn.execute(
        "SELECT COUNT(*) FROM todos WHERE completed = 1" + extra_sql, extra_params,
    ).fetchone()[0]

    # Count unfinished tasks whose due date is before today.
    # The ? is filled by today_str, so the date is not glued into the SQL text.
    overdue_count = conn.execute(
        "SELECT COUNT(*) FROM todos WHERE completed = 0 AND due_date < ?" + extra_sql, [today_str] + extra_params,
    ).fetchone()[0]

    #Hand the 4 numbers back as a dict.
    #HTML will later read counts["all"], counts["active"], and so on.
    return {
        "all": all_count,
        "active": active_count,
        "completed": completed_count,
        "overdue": overdue_count,
    }



# TODO LIST
# GET  = open the page, or search
# POST = the add-todo form was submitted
@app.route("/todos", methods=["GET", "POST"])
def todos():
    # ADD A TODO
    # This runs only when the green + form is submitted.
    if request.method == "POST":
        try:
            # get("todo", ") means: if the field is missing, use "" instead of crashing.
            if request.form.get("todo", "").strip() == "":
                raise ValueError("please enter a task")
            # strip() removes extra spaces from the start and end.
            new_todo = request.form["todo"].strip()

            # The date box is name="due_date".
            # get(..., "") means: if the field is missing, use "" instead of crashing.
            due_date = request.form.get("due_date", "").strip()
            if due_date == "":
                raise ValueError("please enter a due date")

            # This checks that the date text is real YYYY-MM-DD.
            # If it is bad text, strptime raises ValueError.
            datetime.strptime(due_date, "%Y-%m-%d")
            # Read priority from the add form. The form field will be name="priority".
            # If the form did not send priority, use "medium".
            # strip() removes extra spaces. lower() turns "HIGH" into "high".
            priority = request.form.get("priority", "medium").strip().lower()

            # only these 3 words are allowed. Anything else is a form error.
            if priority not in ("low", "medium", "high"):
                raise ValueError("Please choose a priority: low, medium, or high")

            conn = get_db_connection()
            # INSERT saves one new row.
            # ? placeholders keep the values separate from the SQL, which is safer.
            # New todos start as completed = 0 (not done).
            conn.execute(
                "INSERT INTO todos(title, completed, due_date, priority) VALUES (?, ?, ?, ?)",
                (new_todo, 0, due_date, priority),
            )
            # commit writes the change into todos.db.
            conn.commit()
            # close frees the database so it does not stay locked.
            conn.close()

            # Success: save a one-time mesasge to the session
            # success is the category/label. The next GET page can show it.
            flash("Task added", "success")
            return redirect(url_for("todos"))
        except ValueError as e:
            # Empty title or bad/missing date lands here.
            # The red error text is passed to the page as error=e.
            #flash stores that tect with the label "error" for the NEXT page.
            # Do Not render index.html from this POST. Redirect instead.
            # the next GET/ todos builds the list with due_text and todo_filter.
            flash(str(e), "error")
            return redirect(url_for("todos")) 


    # SHOW THE LIST, AND SEARCH
    # This runs for a normal page load, and when the search form is submitted.
    # Search uses GET, so the text is in the URL: /todos?q=sql
    # request.args reads that URL text. "" is the default if q is missing.
    q = request.args.get("q", "").strip()
    try:
        conn = get_db_connection()
        if conn is None:
            raise sqlite3.Error("could not connect to db")

        # Filter comes from the url: /todos?filter=active
        # if url has no filter, use "all" as default
        todo_filter = request.args.get("filter", "all")

        #priority filter comes from the URL: / todos?priority=high
        # "" means no priority filter, so every priority is shown.
        priority_filter = request.args.get("priority", "").strip().lower()

        # start with a basic SQL query to select all todos where 1=1 is always true
        # this allows us to add conditions later without worrying about the initial query
        sql = "select * from todos where 1=1"
        # params is an empty list to store the values for the SQL placeholders
        params = []

        # search text: if q is not empty, add a condition to the SQL query to filter by title
        if q:
            sql += " AND title LIKE ?"
            params.append(f"%{q}%")

        if todo_filter == "active":
            sql += " AND completed = 0"
        elif todo_filter == "completed":
            sql += " AND completed  = 1"
        elif todo_filter == "overdue":
            #date.today().isofromat() gives today's LOCAL date as text, like "2026-12-17".
            # using ? keeps SQL and Python on the exact same local date (no UTC mismatch).
            today_str = date.today().isoformat()
            sql += " AND completed = 0 AND due_date < ?"
            params.append(today_str)

        # Only add the priority rule when the URL asked for low, medium, or high.
        if priority_filter in ("low", "medium", "high"):
            sql += " AND priority = ?"
            params.append(priority_filter)

        # Earliest due date first
        sql += " ORDER BY due_date ASC"
        db_todos = conn.execute(sql, params).fetchall()

        # Count ALL/ACTIVE/COMPLETED/OVERDUE tasks.
        #This must happen BEFORE conn.close(), because it still needs the database.
        counts = get_todo_counts(conn, q, priority_filter)
        # Close the database after both the list and the counts are loaded.
        conn.close()

        # Turn each DB row into a dict and add the extra values the page needs.
        # We append to a new list. Appending to db_todos while looping it would never end.
        todos_list = []
        for row in db_todos:
            item = dict(row)
            
            # due_text(...) turns the date into words like "Due today" or "Overdue by 5 days".
            # we must call the function. The date itself is noy the label.
            item["due_text"] = due_text(item["due_date"])

            # A task is overdue ONLY if its date is in the past AND it is not completed yet.
            #not item["completed"] is True when completed is 0,  and False when completed is 1.

            item["overdue"] = (not item["completed"]) and item["due_text"].startswith("Overdue")
            todos_list.append(item)

        # q is sent back so the search box still shows what was typed.
        return render_template("index.html", todos=todos_list, q=q, todo_filter=todo_filter, counts=counts,priority_filter=priority_filter)
    except sqlite3.Error as e:
        # If the database read fails, still show the page, with the error message.
        return render_template("index.html", todos=[], q=q, counts={"all": 0, "active": 0, "completed": 0, "overdue": 0}, error=f"Database error: {e}", todo_filter="all", priority_filter="")


# CHECK / UNCHECK
# The checkbox form posts here. The URL must include the id: /checked/19
# Typing /checked in the address bar is a GET, so Flask answers Method Not Allowed.
@app.route("/checked/<int:todo_id>", methods=["POST"])
def checked(todo_id):
    conn = get_db_connection()
    # Find this one todo, so we know its current completed value.
    todo = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()

    #safety check: if todo is None, close thr db and go back to the todo page
    if todo is None:
        conn.close()
        flash("Task not found", "error")
        return todos_redirect()
    # not flips 0 to 1, and 1 to 0.
    new_completed = 0 if todo["completed"] == 1 else 1
    conn.execute(
        "UPDATE todos SET completed = ? WHERE id = ?",
        (not todo["completed"], todo_id),
    )
    conn.commit()
    conn.close()

    if new_completed:
        flash("Task marked completed", "success")
    else:
        flash("Task marked as active", "success")
    return todos_redirect()



# DELETE
# Delete only runs for a completed todo: completed = 1.
# The page also disables the Delete button until the box is checked.
# The SQL check is the server-side rule, in case someone sends the request directly.
@app.route("/delete/<int:todo_id>", methods=["POST"])
def delete(todo_id):
    conn = get_db_connection()
    conn.execute(
        "DELETE FROM todos WHERE id = ?",
        (todo_id,),
    )
    conn.commit()
    conn.close()
    flash("Task deleted", "success")
    return todos_redirect()


# UPDATE TITLE
# The update form posts the new title. It no longer has a checkbox.
# completed is not changed here, so renaming a todo does not uncheck it.
@app.route("/update/<int:todo_id>", methods=["POST"])
def update(todo_id):
    title = request.form["title"].strip()
    due_date = request.form.get("due_date", "").strip()
    if title == "" or due_date == "":
        flash("Please enter a title and due date", "error")
        return todos_redirect()
    # check that due_date is in real format
    # if it is invalid text, catch the valueError and go back instead of crashing with 500.
    try:
        datetime.strptime(due_date, "%Y-%m-%d")
        
    except ValueError:
        flash("Please enter a valid due date", "error")
        return todos_redirect()
    #Read the new priority from the update form.
    # If missing, keep "medium".
    priority = request.form.get("priority", "medium").strip().lower()
    # Reject any value that is not low, medium, or high.

    if priority not in ("low", "medium", "high"):
        flash("Please choose a priority: low, medium, or high", "error")
        return todos_redirect()

    conn = get_db_connection()
    conn.execute(
        "update todos set title = ?, due_date=?, priority=? where id = ?",
        (title, due_date, priority, todo_id),
    )
    conn.commit()
    conn.close()
    flash("Task updated", "success")
    return todos_redirect()
