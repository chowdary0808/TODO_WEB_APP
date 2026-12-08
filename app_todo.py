from flask import Flask, redirect, url_for, render_template, request
import random

app = Flask(__name__)

todos = [
    {
        'id': 1,
        'title': 'Write SQL',
        'completed': False
    },
    {
        'id': 2,
        'title': 'Write python code',
        'completed': True
    },
    {
        'id': 3,
        'title': 'Write javascript code',
        'completed': False
    }
]


@app.route("/", methods=["GET", "POST"])
@app.route("/home", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        new_todo = request.form["todo"]
        cur_id = random.randint(1, 1000000)
        todos.append({
            "id": cur_id,
            "title": new_todo,
            "completed": False
        })
    return render_template("index.html", todos=todos)


@app.route("/checked/<int:todo_id>", methods=["POST"])
def checked(todo_id):
    for todo in todos:
        if todo["id"] == todo_id:
            todo["completed"] = not todo["completed"]
            break
    return redirect(url_for("home"))


@app.route("/delete/<int:todo_id>", methods=["POST"])
def delete(todo_id):
    global todos
    for todo in todos:
        if todo["id"] == todo_id:
            todos.remove(todo)
            break
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)
