import logging
from mcp_app import mcp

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