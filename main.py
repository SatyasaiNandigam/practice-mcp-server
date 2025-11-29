from fastmcp import FastMCP
import os
import sqlite3
from typing import TypedDict, List, Optional
import logging
from datetime import datetime, timedelta

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import pytz
from dotenv import load_dotenv

load_dotenv()

GOOGLE_TOKEN_PATH = os.path.join(os.path.dirname(__file__), "token.json")
GOOGLE_CREDENTIALS_PATH = os.path.join(os.path.dirname(__file__), "credentials.json")

SCOPES = os.getenv("SCOPES", '["https://www.googleapis.com/auth/calendar"]')


# Configure your internal logging
logging.basicConfig(
    filename='app.log',
    level=logging.DEBUG, # Often set to DEBUG for file logging
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# -----------------------------------------------------------

def get_calendar_service():
    creds = None

    if os.path.exists(GOOGLE_TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(GOOGLE_TOKEN_PATH, SCOPES)

    # If there are no (valid) credentials, let user sign in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                GOOGLE_CREDENTIALS_PATH, SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(GOOGLE_TOKEN_PATH, "w") as token:
            token.write(creds.to_json())

    service = build("calendar", "v3", credentials=creds)
    return service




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

# ---------------------------------------- DATE TIME -------------------------------------------

@mcp.tool
def current_datetime():
    """
    Get the current system date and time along with weekday information.

    """
    now = datetime.now()
    weekday = now.strftime("%A")  # Full weekday name e.g., "Monday"

    return {
        "datetime": now.isoformat(),
        "weekday": weekday
    }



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
def update_task_status(task_id: int, status: str):
    """
    Update the status of a task in the tasks database.
    
    Args:
        task_id: The unique identifier of the task to be updated.
        status: The new status to set for the task (e.g., "Pending", "Done", "InProgress").
    """
    updated_at = str(datetime.now())
    
    with sqlite3.connect(TASK_DB_PATH) as c:
        c.execute(
            "UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?",
            (status, updated_at, task_id)
        )
        
        return {"status": "ok", "task_id": task_id, "new_status": status}
    

@mcp.tool
def delete_task(task_id: int):
    """
    Delete a task from the tasks database.
    
    Args:
        task_id: The unique identifier of the task to be deleted.
    """
    with sqlite3.connect(TASK_DB_PATH) as c:
        c.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )
        
        return {"status": "ok", "deleted_task_id": task_id}
   
#  ------------------------------------------- NOTES TOOLS ----------------------------------------------------------------------- 
    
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
    
    
@mcp.tool
def delete_note(note_id: int):
    """
    Delete a note from the notes database.
    
    Args:
        note_id: The unique identifier of the note to be deleted.
    """
    with sqlite3.connect(NOTE_DB_PATH) as c:
        c.execute(
            "DELETE FROM notes WHERE id = ?",
            (note_id,)
        )
        
        return {"status": "ok", "deleted_note_id": note_id}
    
# ---------------------------------------------- Google Calendar Tools ----------------------------------------------

@mcp.tool
def list_calendar_events(calendar_id: str = "primary"):
    """
    Retrieve the next 10 upcoming calendar events starting from now.

    This tool is meant for summary views where only a short preview of the
    nearest upcoming events is necessary — for example, a dashboard or UI widget.

    Args: 

        calendar_id : Optional(str) - Google Calendar ID. Default is the primary calendar.
        
    """
    service = get_calendar_service()
    now = datetime.now().isoformat() + "Z"
    local_tz = get_localzone_name()

    events_result = service.events().list(
        calendarId=calendar_id,
        timeMin=now,
        maxResults=10,
        singleEvents=True,
        orderBy="startTime",
        timeZone=local_tz
    ).execute()
    
    events = events_result.get("items", [])
    return events



@mcp.tool
def create_calendar_event(
    summary: str,
    start: str,
    end: str,
    description: str = "",
    recurrence: str = None,   # 🆕 RRULE support
    calendar_id: str = "primary",
    timezone: str = None      # 🆕 auto-timezone
):
    """
    Create Google Calendar event with timezone + recurrence support.
    
    Args:
        start & end: ISO format like "2025-11-29T11:00:00"
        timezone: Optional. If not provided, local timezone auto-detected.
        recurrence: Optional ical rule:
                    Example: "FREQ=WEEKLY;BYDAY=MO,WE,FR"
    """
    service = get_calendar_service()

    # Automatically detect timezone if missing
    if not timezone:
        timezone = get_localzone_name()

    event_data = {
        "summary": summary,
        "description": description,
        "start": {"dateTime": start, "timeZone": timezone},
        "end": {"dateTime": end, "timeZone": timezone},
    }

    # Attach recurrence
    if recurrence:
        event_data["recurrence"] = [f"RRULE:{recurrence}"]

    event = service.events().insert(
        calendarId=calendar_id,
        body=event_data
    ).execute()

    return {"status": "created", "eventId": event.get("id"), "timezone": timezone}



@mcp.tool
def get_events(
    days_ahead: int = 7,
    calendar_id: str = "primary"
):
    """
    Retrieve all upcoming events occurring within a specified number of days.

    This tool is intended for scenarios where an AI agent needs a full view
    of the user's calendar for planning, scheduling, or conflict detection.

    Args: 

        days_ahead : Optional(int) - Number of days from the current time to include in the result. Default is 7 days.
        calendar_id : Optional(int) - Google Calendar ID. Default is the primary calendar.
    """
    service = get_calendar_service()
    now = datetime.now().isoformat() + "Z"
    future = (datetime.now() + timedelta(days=days_ahead)).isoformat() + "Z"
    local_tz = get_localzone_name()

    events_result = service.events().list(
        calendarId=calendar_id,
        timeMin=now,
        timeMax=future,
        singleEvents=True,
        orderBy="startTime",
        timeZone=local_tz
    ).execute()
    

    return events_result.get("items", [])



@mcp.tool
def delete_calendar_event(event_id: str, calendar_id: str = "primary"):
    """
    Delete a single Google Calendar event instance.

    This tool deletes ONLY the specific event instance identified by `event_id`,
    even if the event belongs to a recurring series. The remaining events in the
    recurrence pattern remain untouched.

    Args:
    
        event_id : str - Unique identifier of the event (from Google Calendar API).
        calendar_id : str (optional) - Calendar identifier. Default is "primary" which represents the user's main calendar.

    """
    service = get_calendar_service()
    service.events().delete(calendarId=calendar_id, eventId=event_id).execute()
    return {"status": "deleted", "event": event_id}


@mcp.tool
def delete_series(event_id: str, calendar_id: str = "primary"):
    """
    Delete the entire recurring event series that this event belongs to.

    This tool determines the `recurringEventId` for the given `event_id`,
    and deletes the whole recurring series from the calendar — meaning ALL
    occurrences, past and future, will be removed.

    Args:
        event_id : str - ID of any occurrence of the recurring event series.
        calendar_id : str (optional) - Calendar identifier. Default is "primary".
        
    """
    service = get_calendar_service()
    
    event = service.events().get(calendarId=calendar_id, eventId=event_id).execute()
    series_id = event.get("recurringEventId", event_id)

    service.events().delete(calendarId=calendar_id, eventId=series_id).execute()
    return {"status": "series_deleted", "seriesId": series_id}


@mcp.tool
def delete_future_events(event_id: str, calendar_id: str = "primary"):
    """
    Delete future events of a recurring event series, beginning with the specified occurrence.

    Unlike deleting a single occurrence or deleting the entire series, this operation
    truncates the recurrence by updating the RRULE of the original (master) event to end
    before the selected event's start time. Thus:
       - Past occurrences are untouched
       - The selected event and all future occurrences are removed

    Args:
        event_id : str - ID of a specific occurrence within a recurring event series.
        calendar_id : str (optional) - Calendar identifier. Default is "primary".

    """
    service = get_calendar_service()
    
    event = service.events().get(calendarId=calendar_id, eventId=event_id).execute()
    recurring_id = event.get("recurringEventId")
    if not recurring_id:
        return {"error": "Event not in a series"}
    
    start_cutoff = event["start"]["dateTime"]

    # Modify original series to end before this
    original = service.events().get(calendarId=calendar_id, eventId=recurring_id).execute()
    
    rrule = original["recurrence"][0].replace("RRULE:", "")
    updated_rrule = f"{rrule};UNTIL={start_cutoff.replace(':','').replace('-','')}"
    
    original["recurrence"] = [f"RRULE:{updated_rrule}"]
    
    service.events().update(
        calendarId=calendar_id,
        eventId=recurring_id,
        body=original
    ).execute()

    return {"status": "future events deleted", "cutoff": start_cutoff}


WEEKDAY_MAP = {
    "monday": "MO", "tuesday": "TU", "wednesday": "WE",
    "thursday": "TH", "friday": "FR", "saturday": "SA", "sunday": "SU"
}


@mcp.tool
def schedule_recurring_event(
    summary: str,
    start: str,
    end: str,
    frequency: str,
    weekdays: list = None,
    count: int = None,
    duration_weeks: int = None,
    until: str = None,
    description: str = "",
    calendar_id: str = "primary",
    timezone: str = None
):
    """
    Create a recurring Google Calendar event using structured parameters.

    The LLM must convert the user's natural language into these fields before calling.

    Args: 
        summary : str - Name of the event (e.g., "Standup Meeting").
        start : str - ISO date string "YYYY-MM-DDTHH:MM:SS".
        end : str - ISO date string "YYYY-MM-DDTHH:MM:SS".
        frequency : str- One of: DAILY, WEEKLY, MONTHLY, YEARLY.

        weekdays : Optional(list[str]) - Like ["MO", "WE", "FR"] if FREQ=WEEKLY.
        count : Optional(int) - Number of occurrences.
        duration_weeks : Optional(int) - Alternative to count → convert into count automatically.
        until : Optional(str) - ISO date string for final possible occurrence. Example: "20250131T235959Z".
    """

    service = get_calendar_service()

    # Auto timezone if missing
    if not timezone:
        timezone = get_localzone_name()

    # Build RRULE
    rrule = f"FREQ={frequency.upper()}"

    if weekdays:
        rrule += f";BYDAY={','.join(weekdays)}"

    # Convert duration → count
    if duration_weeks and not count:
        count = duration_weeks * len(weekdays or ["MO","TU","WE","TH","FR"])

    if count:
        rrule += f";COUNT={count}"

    if until:
        rrule += f";UNTIL={until.replace('-', '').replace(':', '')}"

    event_data = {
        "summary": summary,
        "description": description,
        "start": {"dateTime": start, "timeZone": timezone},
        "end": {"dateTime": end, "timeZone": timezone},
        "recurrence": [f"RRULE:{rrule}"]
    }

    event = service.events().insert(
        calendarId=calendar_id,
        body=event_data
    ).execute()

    return {
        "status": "created",
        "rrule": rrule,
        "eventId": event.get("id"),
        "timezone": timezone
    }
    
    
# ---------------------------------------- WEB Scraper -------------------------------------

@mcp.tool
def web_scrape(
    url: str,
    depth: int = 0,
    same_domain: bool = True,
    max_chars: int = 5000
):
    """
    Crawl and scrape visible content from a webpage, optionally following links.

    Args: 
    
        url : str - Starting webpage URL to scrape.
        depth : int, optional - How many link levels to crawl.    0 = only the given page. 1 = follow links from page once, etc.  
        same_domain : bool, optional - Prevents the crawler from leaving the target domain when True.
        max_chars : int, optional - Maximum characters per page returned to keep responses manageable.

   
    """

    visited = set()
    results = []

    def scrape_page(current_url, current_depth):
        if current_url in visited or current_depth > depth:
            return
        visited.add(current_url)

        try:
            response = requests.get(current_url, timeout=8)
            response.raise_for_status()
        except Exception as e:
            results.append({"url": current_url, "error": str(e)})
            return

        soup = BeautifulSoup(response.text, "html.parser")

        # Remove non-visible elements
        for t in soup(["script", "style", "noscript"]):
            t.extract()

        title = soup.title.string.strip() if soup.title else ""
        headings = [h.get_text(strip=True) for h in soup.find_all(["h1","h2","h3"])]

        text = " ".join(soup.get_text().split())
        text = text[:max_chars]  # limit output

        # Collect local links
        base = current_url
        local_domain = urlparse(url).netloc
        links = []
        for a in soup.find_all("a", href=True):
            link = urljoin(base, a["href"])
            if same_domain and urlparse(link).netloc != local_domain:
                continue
            if link.startswith("http"):
                links.append(link)

        results.append({
            "url": current_url,
            "title": title,
            "headings": headings,
            "content": text,
            "links": links[:20]  # cap link explosion
        })

        for link in links[:10]:  # crawl limit
            scrape_page(link, current_depth + 1)

    scrape_page(url, 0)

    return {
        "status": "ok",
        "pages": results
    }


if __name__ == '__main__':
    mcp.run(transport="streamable-http")