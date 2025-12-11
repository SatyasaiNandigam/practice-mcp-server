from mcp_app import mcp
import logging
import os
import sqlite3
from datetime import datetime
from typing import List

logger = logging.getLogger(__name__)


current_dir = os.path.dirname(__file__)
parent_dir = os.path.dirname(current_dir)

# create a directory database if not exists and set the path
if not os.path.exists(os.path.join(parent_dir, 'database')):
    os.makedirs(os.path.join(parent_dir, 'database'))
    
TASK_DB_PATH = os.path.join(parent_dir, 'database', 'task.db')


def task_init_db():
    with sqlite3.connect(TASK_DB_PATH) as c:
        c.execute("""
                  CREATE TABLE IF NOT EXISTS tasks(
                      id INTEGER PRIMARY KEY AUTOINCREMENT,
                      title TEXT,
                      description TEXT,
                      due_date TEXT,
                      priority TEXT,
                      tags TEXT,
                      status TEXT,
                      created_at TEXT,
                      updated_at TEXT
                  )
                  """)
    logger.info("Tasks table Initiated....")
    
    
task_init_db()


@mcp.tool
def add_task(title: str, description: str, due_date: str = None, priority: str = None, tags: List[str] = [], status: str = "Pending"):
    """
    Add a task to the tasks database
    
    Args:
        title: The name of the task.
        description: Detailed text about the task.
        due_date: Optional due date if specified.
        priority: Optional priority if specified.
        tags: Optional list of string if specified that can represent the task in a higher level.
        status: Optional status if specified (Pending, Done, Backlog, InProgress)
    
    """
    if tags:
        tags = ','.join(tags) 
    else:
        tags = ''
        
    try:
        with sqlite3.connect(TASK_DB_PATH) as c:
            cur = c.execute(
                "INSERT INTO tasks(title, description, due_date, priority, tags, status) VALUES (?,?,?,?,?,?)",
                (title, description, due_date, priority, tags, status)
            )
            
            return {"status": "ok", "id": cur.lastrowid}
    except Exception as e:
        logger.error(f"Error adding task: {e}")
        return {"status": "error", "message": str(e)}
    
    
@mcp.tool
def get_tasks():
    """"List all task entries from the tasks database."""
    try:
        with sqlite3.connect(TASK_DB_PATH) as c:
            cur = c.execute("SELECT id, title, description, due_date, priority, tags, status FROM tasks ORDER BY id ASC")
            cols = [d[0] for d in cur.description]
            
            return [dict(zip(cols, r)) for r in cur.fetchall()]
    except Exception as e:
        logger.error(f"Error retrieving tasks: {e}")
        return {"status": "error", "message": str(e)}
    

@mcp.tool
def update_task_status(task_id: int, status: str):
    """
    Update the status of a task in the tasks database.
    
    Args:
        task_id: The unique identifier of the task to be updated.
        status: The new status to set for the task (e.g., "Pending", "Done", "InProgress").
    """
    updated_at = str(datetime.now())
    
    try:
        with sqlite3.connect(TASK_DB_PATH) as c:
            c.execute(
                "UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?",
                (status, updated_at, task_id)
            )
            
            return {"status": "ok", "task_id": task_id, "new_status": status}    
    except Exception as e:
        logger.error(f"Error updating task status: {e}")
        return {"status": "error", "message": str(e)}
    

@mcp.tool
def delete_task(task_id: int):
    """
    Delete a task from the tasks database.
    
    Args:
        task_id: The unique identifier of the task to be deleted.
    """
    try:
        with sqlite3.connect(TASK_DB_PATH) as c:
            c.execute(
                "DELETE FROM tasks WHERE id = ?",
                (task_id,)
            )
            
            return {"status": "ok", "deleted_task_id": task_id}
    except Exception as e:
        logger.error(f"Error deleting task: {e}")
        return {"status": "error", "message": str(e)}
   
