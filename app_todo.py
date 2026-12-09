from flask import Flask, redirect, url_for, render_template, request
import random
import sqlite3

app = Flask(__name__)

def get_db_connection():
    conn = sqlite3.connect("todos.db")
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/", methods=["GET", "POST"])
@app.route("/home", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        try:
            if request.form["todo"].strip() == "":
                raise ValueError("please enter a task")
            else:
                new_todo = request.form["todo"].strip()
                conn = get_db_connection()
                conn.execute("INSERT INTO todos (title, completed) VALUES (?, ?)", (new_todo, 0))
                conn.commit()
                conn.close()
                return redirect(url_for("home"))
        except ValueError as e:
            conn = get_db_connection()
            todos = conn.execute("SELECT * FROM todos").fetchall()
            conn.close()
            return render_template("index.html", todos=todos, error=e)
    conn = get_db_connection()
    db_todos = conn.execute("SELECT * FROM todos").fetchall()
    conn.close()
    return render_template("index.html", todos=db_todos)



@app.route("/checked/<int:todo_id>", methods=["POST"])
def checked(todo_id):
    conn = get_db_connection()
    todo = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    conn.execute("UPDATE todos SET completed = ? WHERE id = ?", (not todo["completed"], todo_id))
    conn.commit()
    conn.close()
    return redirect(url_for("home"))


@app.route("/delete/<int:todo_id>", methods=["POST"])
def delete(todo_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)
