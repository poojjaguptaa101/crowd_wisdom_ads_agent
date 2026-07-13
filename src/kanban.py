import sqlite3
import json
from datetime import datetime
from src.config import DB_PATH

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS kanban_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT NOT NULL DEFAULT 'Backlog',
            assigned_to TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            comments TEXT DEFAULT '[]'
        )
    """)
    conn.commit()
    conn.close()

def create_task(title, description, assigned_to):
    initialize_db()
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    cursor.execute("""
        INSERT INTO kanban_tasks (title, description, status, assigned_to, created_at, updated_at, comments)
        VALUES (?, ?, 'Backlog', ?, ?, ?, '[]')
    """, (title, description, assigned_to, now_str, now_str))
    conn.commit()
    task_id = cursor.lastrowid
    conn.close()
    return task_id

def update_task_status(task_id, status):
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    cursor.execute("""
        UPDATE kanban_tasks
        SET status = ?, updated_at = ?
        WHERE id = ?
    """, (status, now_str, task_id))
    conn.commit()
    conn.close()

def add_task_comment(task_id, comment):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get current comments
    cursor.execute("SELECT comments FROM kanban_tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return False
        
    comments = json.loads(row['comments'])
    now_str = datetime.now().isoformat()
    comments.append({
        "timestamp": now_str,
        "text": comment
    })
    
    cursor.execute("""
        UPDATE kanban_tasks
        SET comments = ?, updated_at = ?
        WHERE id = ?
    """, (json.dumps(comments), now_str, task_id))
    
    conn.commit()
    conn.close()
    return True

def get_tasks():
    initialize_db()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM kanban_tasks ORDER BY id ASC")
    rows = cursor.fetchall()
    tasks = [dict(row) for row in rows]
    conn.close()
    return tasks

def get_task_by_id(task_id):
    initialize_db()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM kanban_tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    task = dict(row) if row else None
    conn.close()
    return task

def reset_board():
    initialize_db()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM kanban_tasks")
    conn.commit()
    conn.close()

def format_board_markdown():
    tasks = get_tasks()
    categories = {"Backlog": [], "In Progress": [], "Done": [], "Failed": []}
    for t in tasks:
        categories[t['status']].append(t)
        
    lines = ["# Hermes Multi-Agent Kanban Board\n"]
    for status, status_tasks in categories.items():
        lines.append(f"## {status} ({len(status_tasks)})")
        if not status_tasks:
            lines.append("*No tasks*")
        for t in status_tasks:
            lines.append(f"### Task #{t['id']}: {t['title']}")
            lines.append(f"- **Assigned To**: `{t['assigned_to']}`")
            lines.append(f"- **Description**: {t['description']}")
            comments = json.loads(t['comments'])
            if comments:
                lines.append("- **Logs / Comments**:")
                for c in comments[-3:]:  # Show last 3 comments
                    lines.append(f"  - *[{c['timestamp'][:16]}]* {c['text']}")
            lines.append("")
    return "\n".join(lines)
