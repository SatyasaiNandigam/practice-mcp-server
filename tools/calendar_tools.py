from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import pytz
from tzlocal import get_localzone_name
import dateparser
import os
import logging
from datetime import datetime, timedelta
from mcp_app import mcp
from dotenv import load_dotenv

load_dotenv()

current_dir = os.path.dirname(__file__)
parent_dir = os.path.dirname(current_dir)

GOOGLE_TOKEN_PATH = os.path.join(parent_dir, "token.json")
GOOGLE_CREDENTIALS_PATH = os.path.join(parent_dir, "credentials.json")

SCOPES = os.getenv("SCOPES", '["https://www.googleapis.com/auth/calendar"]')



logger = logging.getLogger(__name__)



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
def list_calendar_events(calendar_id: str = "primary"):
    """
    Retrieve the next 10 upcoming calendar events starting from now.

    This tool is meant for summary views where only a short preview of the
    nearest upcoming events is necessary — for example, a dashboard or UI widget.

    Args: 

        calendar_id : Optional(str) - Google Calendar ID. Default is the primary calendar.
        
    """
    try:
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
    except Exception as e:
        logger.error(f"Error listing calendar events: {e}")
        return {"status": "error", "message": str(e)}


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
    try:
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
    
    except Exception as e:
        logger.error(f"Error creating calendar event: {e}")
        return {"status": "error", "message": str(e)}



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
    try:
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
    
    except Exception as e:
        logger.error(f"Error getting events: {e}")
        return {"status": "error", "message": str(e)}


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
    try:
        service = get_calendar_service()
        service.events().delete(calendarId=calendar_id, eventId=event_id).execute()
        return {"status": "deleted", "event": event_id}
    except Exception as e:
        logger.error(f"Error deleting calendar event: {e}")
        return {"status": "error", "message": str(e)}
    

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
    try:
        service = get_calendar_service()
        
        event = service.events().get(calendarId=calendar_id, eventId=event_id).execute()
        series_id = event.get("recurringEventId", event_id)

        service.events().delete(calendarId=calendar_id, eventId=series_id).execute()
        return {"status": "series_deleted", "seriesId": series_id}
    except Exception as e:
        logger.error(f"Error deleting series of events: {e}")
        return {"status": "error", "message": str(e)}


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
    try:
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
    except Exception as e:
        logger.error(f"Error deleting future events: {e}")
        return {"status": "error", "message": str(e)}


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
    try:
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
    except Exception as e:
        logger.error(f"Error Scheduling reccuring event: {e}")
        return {"status": "error", "message": str(e)}
   