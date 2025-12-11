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

import tools.calendar_tools
import tools.notes_tools
import tools.tasks_tools
import tools.web_scraper
import tools.semantic_search_tools

# Configure your internal logging
logging.basicConfig(
    filename='app.log',
    level=logging.DEBUG, # Often set to DEBUG for file logging
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)



if __name__ == '__main__':
    mcp.run(transport="streamable-http")