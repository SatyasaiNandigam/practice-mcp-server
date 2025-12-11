import os
import sqlite3
import logging
from mcp_app import mcp
from datetime import datetime
from typing import List
from services.index_service import NotesIndexService


logger = logging.getLogger(__name__)

# note db path on the parent directory and file name note.db
current_dir = os.path.dirname(__file__)
parent_dir = os.path.dirname(current_dir)

# create a directory database if not exists and set the path
if not os.path.exists(os.path.join(parent_dir, 'database')):
    os.makedirs(os.path.join(parent_dir, 'database'))

NOTE_DB_PATH = os.path.join(parent_dir, 'database', 'note.db')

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
  
  
notes_init_db()

@mcp.tool
def add_note(title: str, content: str, summary: str, tags: List[str] = [], source: str = None):
    """
    Add a note to the notes database
    
    Args:
        title: The name of the note as String.
        content: Content that this notes refers to as String.
        summary: summarized information regarding this note as String.
        tags: Optional list of strings if specified that can represent the note in a higher level.
        source: Optional information from which the content is fetched from like (links, research paper name , etc.) as String.
        
    """
    
    if tags:
        tags = ','.join(tags)
    else:
        tags = ""
    
    created_at = str(datetime.now())
        
    try:
        with sqlite3.connect(NOTE_DB_PATH) as c:
            cur = c.execute(
                "INSERT INTO notes(title, content, summary, tags, source, created_at) VALUES (?,?,?,?,?,?)",
                (title, content, summary, tags, source, created_at)
            )     
            
            new_note_id = cur.lastrowid
            
            c.commit()
            
            index = NotesIndexService(db_path=NOTE_DB_PATH)
            index.upsert_note(note_id=new_note_id)
            logger.info(f"Note added with ID to Qdrant: {new_note_id}")
            
            return {"status": "ok", "id": new_note_id}
        
    except Exception as e:
        logger.error(f"Error adding notes: {e}")
        return {"status": "error", "message": str(e)}
    
@mcp.tool
def get_notes(tags: List[str] = None):
    """
    List notes entries from the notes database
    
    Args:
        tags: Optional argument having list of strings for filteirng the notes.
    """
    
    
    base_query = "SELECT * FROM notes"
    
    try:
        if tags is None or not tags:
            # If no tags, return the query to get all notes
            final_query = base_query + ";"
            with sqlite3.connect(NOTE_DB_PATH) as c:
                cur = c.execute(final_query)
                cols = [d[0] for d in cur.description]
                
                return [dict(zip(cols, r)) for r in cur.fetchall()]
        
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
        
        final_query = f"{base_query} WHERE {where_clause} ORDER BY id ASC;"
        
        
        with sqlite3.connect(NOTE_DB_PATH) as c:
            cur = c.execute(final_query)
            cols = [d[0] for d in cur.description]
            
            return [dict(zip(cols, r)) for r in cur.fetchall()]
        
    except Exception as e:
        logger.error(f"Error retrieving notes: {e}")
        return {"status": "error", "message": str(e)}
    
@mcp.tool
def search_notes(column: str, values: List[str]):
    """
    Search notes from the notes database
    
    Args:
        column: column name for which we need to search
        values: List of values that needs to find a match for
    """
    try: 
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
    except Exception as e:
        logger.error(f"Error searching notes: {e}")
        return {"status": "error", "message": str(e)}
    
        
@mcp.tool
def notes_schema_description():
    """
    Get the columns and their datatypes information that are present in the notes table as a list of dictionaries.
    """
    try:
        with sqlite3.connect(NOTE_DB_PATH) as c:
            cur = c.execute("PRAGMA table_info(notes)")
            columns_data = cur.fetchall()
            
            return [{col_info[1] : col_info[2]} for col_info in columns_data]
    except Exception as e:
        logger.error(f"Error retrieving notes schema: {e}")
        return {"status": "error", "message": str(e)}
    
    
@mcp.tool
def delete_note(note_id: int):
    """
    Delete a note from the notes database.
    
    Args:
        note_id: The unique identifier of the note to be deleted.
    """
    try:
        with sqlite3.connect(NOTE_DB_PATH) as c:
            c.execute(
                "DELETE FROM notes WHERE id = ?",
                (note_id,)
            )
            
            return {"status": "ok", "deleted_note_id": note_id}
    except Exception as e:
        logger.error(f"Error deleting note: {e}")
        return {"status": "error", "message": str(e)}
    
