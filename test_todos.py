# Importing main_app loads Flask, the routes, and the database helper.
import main_app
from db import get_db_connection

def test_todos_page_loads():
    #test_client() acts like a browser, but without opening chrome.
    client = main_app.app.test_client()

    #Ask for the todo page, the same as visiting /todos.
    response  = client.get('/todos')
    #check that the response is 200, meaning success.
    assert response.status_code == 200

def test_todos_page_shows_title():
    client = main_app.app.test_client()
    response = client.get("/todos")

    #response.data is the HTML bytes. Decode turns it into text.
    html = response.data.decode()

    #The page should contain the heading from index.html.
    assert "Todo App" in html


def test_empty_todo_is_rejected():
    client = main_app.app.test_client()

    # POST to /todos, same as submitting the add form.
    # folloe_redirects=True tells the test client to follow the redirect.
    # back to /todos, the same way a browser would.
    response = client.post('/todos', data= {"todo":"", "due_date": "2026-12-31", "priority": "medium"}, follow_redirects=True,)
    html = response.data.decode()

    #Empty title should flash this error and not save a blank task.
    assert response.status_code == 200
    assert "please enter a task" in html

def test_missing_due_date_is_rejected():
    client = main_app.app.test_client()

    # Title is filled in, but due_date is empty.
    response = client.post("/todos", data={"todo":"Buy milk", "due_date": "", "priority": "medium"}, follow_redirects=True)

    html = response.data.decode()
    assert response.status_code == 200
    assert "please enter a due date" in html


def test_invalid_priority_is_rejected():
    client = main_app.app.test_client()
    # Title and date are fine, but priority is not allowed.
    response = client.post("/todos", data={"todo":"Buy milk", "due_date": "2026-12-31", "priority": "urgent"}, follow_redirects=True,)
    html = response.data.decode()
    assert response.status_code == 200
    assert "Please choose a priority: low, medium, or high" in html


def test_can_add_todo():
    client = main_app.app.test_client()

    # A unique title so we can find this test task later.
    title = "pytest and test"
    response = client.post("/todos", data={"todo":title, "due_date": "2026-12-31", "priority": "medium"}, follow_redirects=True,)
    html = response.data.decode()

    # The task should be in the HTML, and the due date and priority should be correct.
    assert response.status_code == 200
    assert "Task added" in html
    assert title in html

    # Find the id of the task we just added. Delete needs the id, not the title.
    conn = get_db_connection()
    row = conn.execute("SELECT id FROM todos WHERE title = ?", (title,)).fetchone()
    conn.close()

    # POST to /delete/<id>, same as clicking the Delete on the page.
    delete_response  = client.post(f"/delete/{row['id']}", follow_redirects=True)
    delete_html = delete_response.data.decode()

    # The task should be deleted, and the page should show the message.
    assert "Task deleted" in delete_html
    assert title not in delete_html
    assert delete_response.status_code == 200
    


def test_can_delete_todo():
    client = main_app.app.test_client()

    title = "pytest complete test"

    #First add a tasl, so this test has something o complete.
    client.post("/todos", data={"todo":title, "due_date": "2026-12-31", "priority": "medium"}, follow_redirects=True,)

    conn = get_db_connection()
    row = conn.execute("SELECT id FROM todos WHERE title = ? ORDER BY id DESC", (title,)).fetchone()    
    conn.close()

    # POST to /checked/<id>, same as clicking complete on the page.
    complete_response = client.post(f"/checked/{row['id']}", follow_redirects=True)
    complete_html = complete_response.data.decode()
    

    assert complete_response.status_code == 200
    assert "Task marked completed" in complete_html

    # Clean up: delete the test task.
    delete_response = client.post(f"/delete/{row['id']}", follow_redirects=True)
    delete_html = delete_response.data.decode()

    assert delete_response.status_code == 200
    assert "Task deleted" in delete_html
    assert title not in delete_html

def test_can_update_todo():
    client = main_app.app.test_client()
    old_title = "pytest update old"
    new_title = "pytest update new"

    client.post("/todos", data={"todo":old_title, "due_date": "2026-12-31", "priority": "low"}, follow_redirects=True,)
    conn = get_db_connection()
    row = conn.execute("SELECT id FROM todos WHERE title = ? ORDER BY id DESC", (old_title,)).fetchone()
    conn.close()

    update_response = client.post((f"/update/{row['id']}"), data={"title":new_title, "due_date": "2026-12-31", "priority": "low"}, follow_redirects=True,)
    update_html = update_response.data.decode()

    assert update_response.status_code == 200
    assert "Task updated" in update_html
    assert new_title in update_html
    assert old_title not in update_html

    delete_response = client.post(f"/delete/{row['id']}", follow_redirects=True)
    delete_html = delete_response.data.decode()

    assert delete_response.status_code == 200
    assert "Task deleted" in delete_html
    assert new_title not in delete_html


def test_priority_filter_shows_only_matching_todos():
    client = main_app.app.test_client()

    high_title = "pytest priority high"
    low_title = "pytest priority low"

    client.post(
        "/todos",
        data={"todo": high_title, "due_date": "2026-12-31", "priority": "high"},
        follow_redirects=True,
    )
    client.post(
        "/todos",
        data={"todo": low_title, "due_date": "2026-12-31", "priority": "low"},
        follow_redirects=True,
    )

    response = client.get("/todos?priority=high")
    html = response.data.decode()

    assert response.status_code == 200
    assert high_title in html
    assert low_title not in html

    conn = get_db_connection()
    rows = conn.execute(
        "SELECT id FROM todos WHERE title IN (?, ?)",
        (high_title, low_title),
    ).fetchall()
    conn.close()

    for row in rows:
        client.post(f"/delete/{row['id']}", follow_redirects=True)