from fastmcp import FastMCP
import os
import sqlite3
from typing import TypedDict, List, Optional
import logging
from datetime import datetime

# Configure your internal logging
logging.basicConfig(
    filename='app.log',
    level=logging.DEBUG, # Often set to DEBUG for file logging
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# -----------------------------------------------------------



TASK_DB_PATH = os.path.join(os.path.dirname(__file__), 'task.db')
NOTE_DB_PATH = os.path.join(os.path.dirname(__file__), 'note.db')


mcp = FastMCP(name="PersonaTracker")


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
    

def notes_init_db():
    with sqlite3.connect(NOTE_DB_PATH) as c:
        c.execute("""
                  CREATE TABLE IF NOT EXISTS notes(
                      id INTEGER PRIMARY KEY AUTOINCREMENT,
                      title TEXT,
                      content TEXT,
                      summary TEXT,
                      tags TEXT,
                      source TEXT,
                      created_at TEXT
                  )
                  """)
    logger.info("Notes table Initiated .....")
        
        
task_init_db() 
notes_init_db()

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
    with sqlite3.connect(TASK_DB_PATH) as c:
        cur = c.execute(
            "INSERT INTO tasks(title, description, due_date, priority, tags, status) VALUES (?,?,?,?,?,?)",
            (title, description, due_date, priority, tags, status)
        )
        
        return {"status": "ok", "id": cur.lastrowid}
    
    
@mcp.tool
def get_tasks():
    """"List all task entries from the tasks database."""
    with sqlite3.connect(TASK_DB_PATH) as c:
        cur = c.execute("SELECT id, title, description, due_date, priority, tags, status FROM tasks ORDER BY id ASC")
        cols = [d[0] for d in cur.description]
        
        return [dict(zip(cols, r)) for r in cur.fetchall()]
    
    
@mcp.tool
def add_note(title: str, content: str, summary: str, tags: List[str] = [], source: str = None):
    """
    Add a note to the notes database
    
    Args:
        title: The name of the note.
        content: Content that this notes refers to.
        summary: summarized information regarding this note.
        tags: Optional list of strings if specified that can represent the note in a higher level.
        source: Optional information from which the content is fetched from like (links, research paper name , etc.).
        
    """
    
    if tags:
        tags = ','.join(tags)
    
    created_at = str(datetime.now())
        
    with sqlite3.connect(NOTE_DB_PATH) as c:
        cur = c.execute(
            "INSERT INTO notes(title, content, summary, tags, source, created_at) VALUES (?,?,?,?,?,?)",
            (title, content, summary, tags, source, created_at)
        )
        
        return {"status": "ok", "id": cur.lastrowid}
    
    
@mcp.tool
def get_notes(tags: List[str] = None):
    """
    List notes entries from the notes database
    
    Args:
        tags: Optional argument having list of strings for filteirng the notes.
    """
    
    print("tags: ", tags, flush=True)
    
    base_query = "SELECT * FROM notes"

    if tags is None or not tags:
        # If no tags, return the query to get all notes
        base_query = base_query + ";"
    
    # 1. Prepare conditions for the WHERE clause
    conditions = []
    
    for tag in tags:
        # Sanitize the tag to prevent SQL injection (simple replacement)
        sanitized_tag = tag.replace("'", "''") 
        
        # Build the robust LIKE condition: 
        # (',' || tags || ',') ensures a comma delimiter on both sides of every tag
        condition = f"(',' || tags || ',') LIKE '%,{sanitized_tag},%'"
        conditions.append(condition)
    
    # 2. Join the conditions with OR
    where_clause = " OR ".join(conditions)
    
    # 3. Combine parts to form the final query
    if conditions:
        final_query = f"{base_query} WHERE {where_clause} ORDER BY id ASC;"
    else:
        final_query = base_query
    
    with sqlite3.connect(NOTE_DB_PATH) as c:
        cur = c.execute(final_query)
        cols = [d[0] for d in cur.description]
        
        return [dict(zip(cols, r)) for r in cur.fetchall()]
    
    
@mcp.tool
def search_notes(column: str, values: List[str]):
    """
    Search notes from the notes database
    
    Args:
        column: column name for which we need to search
        values: List of values that needs to find a match for
    """
    
    base_query = "SELECT * FROM notes"

    if values is None or not values:
        # If no values are provided, select all notes
        return base_query + ";"
    
    # Sanitize the column name by wrapping it in double quotes 
    # to handle potential reserved keywords or spaces in names
    clean = column.replace('"', '')
    safe_column = f'"{clean}"'
    
    conditions = []
    for value in values:
        # 1. Sanitize the value for SQL: replace single quotes with two single quotes
        sanitized_value = value.replace("'", "''")
        
        # 2. Build the condition using LIKE with wildcards (%) 
        # to find the value anywhere within the column text.
        # Example: "content" LIKE '%search_term%'
        condition = f"{safe_column} LIKE '%{sanitized_value}%'"
        conditions.append(condition)
    
    # 3. Join all individual conditions with the OR operator
    where_clause = " OR ".join(conditions)
    
    # 4. Combine parts to form the final query
    final_query = f"{base_query} WHERE {where_clause};"
    
    
    with sqlite3.connect(NOTE_DB_PATH) as c:
        cur = c.execute(final_query)
        cols = [d[0] for d in cur.description]
        
        return [dict(zip(cols, r)) for r in cur.fetchall()]
       
@mcp.tool
def notes_schema_description():
    """
    Get the columns and their datatypes information that are present in the notes table as a list of dictionaries.
    """
    
    with sqlite3.connect(NOTE_DB_PATH) as c:
        cur = c.execute("PRAGMA table_info(notes)")
        columns_data = cur.fetchall()
        
        return [{col_info[1] : col_info[2]} for col_info in columns_data]

if __name__ == '__main__':
    mcp.run(transport="streamable-http")