from mcp_app import mcp
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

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

    def scrape_page(current_url, current_depth, ):
        if current_url in visited or current_depth > depth:
            return
        visited.add(current_url)

        try:
            response = requests.get(current_url, timeout=8, headers={'User-Agent' : "Magic Browser"})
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

