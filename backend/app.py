import os
import socket
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, request, jsonify

app = Flask(__name__)


def get_db():
    """Return a connection to the application database."""
    with open("/run/secrets/db_password", encoding="utf-8") as f:
        password = f.read().strip()

    return psycopg2.connect(
        host=os.getenv("DB_HOST", "db"),
        dbname="swarmtask",
        user="swarmuser",
        password=password,
        connect_timeout=3
    )


def init_db():
    """Create the tasks table if it does not already exist."""
    conn = get_db()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS tasks (
                        id SERIAL PRIMARY KEY,
                        title VARCHAR(255) NOT NULL,
                        completed BOOLEAN DEFAULT FALSE,
                        created_at TIMESTAMP
                            DEFAULT CURRENT_TIMESTAMP
                    )
                """)
    finally:
        conn.close()


@app.get("/api/tasks")
def get_tasks():
    """Return all tasks ordered by most recently created identifier."""
    conn = get_db()
    try:
        with conn.cursor(
            cursor_factory=RealDictCursor
        ) as cur:
            cur.execute(
                "SELECT * FROM tasks ORDER BY id DESC"
            )
            return jsonify(cur.fetchall())
    finally:
        conn.close()


@app.post("/api/tasks")
def add_task():
    """Create a task from a valid title in the request body."""
    data = request.get_json(silent=True) or {}
    title = data.get("title", "")

    if not isinstance(title, str):
        return jsonify(error="Invalid title"), 400

    title = title.strip()

    if not title or len(title) > 255:
        return jsonify(error="Invalid title"), 400

    conn = get_db()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO tasks (title) VALUES (%s)",
                    (title,)
                )
        return jsonify(message="Task created"), 201
    finally:
        conn.close()


@app.patch("/api/tasks/<int:task_id>")
def update_task(task_id):
    """Toggle the completion status of a task."""
    conn = get_db()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE tasks
                    SET completed = NOT completed
                    WHERE id = %s
                """, (task_id,))
                if cur.rowcount == 0:
                    return jsonify(error="Not found"), 404

        return jsonify(message="Task updated")
    finally:
        conn.close()


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    """Delete a task by its identifier."""
    conn = get_db()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM tasks WHERE id = %s",
                    (task_id,)
                )
                if cur.rowcount == 0:
                    return jsonify(error="Not found"), 404

        return jsonify(message="Task deleted")
    finally:
        conn.close()


@app.get("/api/health")
def health():
    """Return the application's health and current instance."""
    try:
        conn = get_db()
        conn.close()

        return jsonify(
            status="healthy",
            instance=socket.gethostname()
        )
    except (OSError, psycopg2.Error):
        return jsonify(status="unhealthy"), 503
