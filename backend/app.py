import os
import socket
import psycopg2
from psycopg2.extras import RealDictConnection
from flask import Flask, request, jsonify

app = Flask(__name__)


def get_db():
    with open("/run/secrets/db_password") as f:
        password = f.read().strip()

    return psycopg2.connect(
        host=os.getenv("DB_HOST", "db"),
        dbname="swarmtask",
        user="swarmuser",
        password=password,
        connect_timeout=3
    )


def init_db():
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
    try:
        conn = get_db()
        conn.close()

        return jsonify(
            status="healthy",
            instance=socket.gethostname()
        )
    except Exception:
        return jsonify(status="unhealthy"), 503
