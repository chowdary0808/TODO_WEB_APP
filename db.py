# Database helper for the whole project.
# Other route files import get_db_connection from here.
# Keeping SQLite in one place means we do not copy the same open/close code
# into weather, todos, and every future mini-app.

import sqlite3


def get_db_connection():
    # Open (or create) the SQLite file todos.db.
    # Try/except: if the file cannot be opened, print the error and return None
    # instead of crashing the whole app.
    try:
        conn = sqlite3.connect("todos.db")
        # row_factory makes each row act like a dict: row["title"], row["completed"].
        # Without this, a row is a tuple and you would write row[1].
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        print(f"could not connect to db: {e}")
        return None
def init_db():
    #open a connection to todos.db using the helper function above.
    conn = get_db_connection()

    # safety check: if opening the db fails, stop here instead of crashing the app.
    if conn is None:
        return
    
    # create the todos table only if it doesn't exist yet.
    # If not exsists protects your existing rows from being deleted or causing an error.
    # try:
    #     conn.execute("CREATE TABLE IF NOT EXISTS todos (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, completed INTEGER DEFAULT 0)")
    # except sqlite3.Error as e:
    #     print(f"could not create table: {e}")
    #     conn.close()
    #     return


    #------------------------------------------------------------------------------------------------#
    try: 
        # create the todos table with a check to see if it already exists.
        # This version includes due_date and priority for brand-new database.

        conn.execute("""
            CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            completed INTEGER DEFAULT 0,
            due_date TEXT,
            priority TEXT DEFAULT "medium"
            )"""
        )

        # PRAGMA table_info returns one row per existing column;
        # We collect the cloumn names so we can see what is missing.
        columns = [row["name"] for row in conn.execute("PRAGMA table_info(todos)")]


        #your current todos.db already exsists, so CREATE TABLE did nothing.
        #ALTER TABLE adds a colum without deleting old tasks.
        if "due_date" not in columns:
            conn.execute("ALTER TABLE todos ADD COLUMN due_date TEXT")
        if "priority" not in columns:
            conn.execute ("ALTER TABLE todos ADD COLUMN priority TEXT DEFAULT 'medium'")
        # commit saves the CREATE AND ALTER changes into todos.db.
        conn.commit()
        conn.close()
    except sqlite3.Error as e:
        print(f"could not create or alter table: {e}")
        # close the connection to the database.
        conn.close()
        return