scraper_code = """
import requests
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

def is_url_allowed(url: str, user_agent: str = "*") -> bool:
    \"""
    Check robots.txt for a given URL to see if scraping is allowed.

    Args:
        url: The target URL to check.
        user_agent: The user-agent to simulate in robots.txt check.

    Returns:
        True if URL is allowed to be fetched, False otherwise.
    \"""
    try:
        parsed = requests.utils.urlparse(url)
        robots_url: str = urljoin(f"{parsed.scheme}://{parsed.netloc}", "/robots.txt")
        parser: RobotFileParser = RobotFileParser()
        parser.set_url(robots_url)
        parser.read()
    except Exception as e:
        return False

    try:
        allowed = parser.can_fetch(user_agent, url)
        return allowed
    except Exception as e:
        return False


def scrape_url(url: str, user_agent: str = "*") -> str:
    \"""
    Scrape HTML content from a URL after validating robots.txt.

    Args:
        url: The target URL to scrape.
        user_agent: The user-agent to use for scraping and robots check.

    Returns:
        The HTML content of the page.

    Raises:
        RuntimeError: If robots.txt disallows scraping or HTTP request fails.
    \"""

    # Check of scraping allowed by robots.txt
    try:
        if not is_url_allowed(url, user_agent):
            msg = f"Scraping disallowed by robots.txt for URL: {url}"
            raise RuntimeError(msg)
    except Exception as e:
        raise
        
    # Retrieve content from URL
    headers: dict[str, str] = {"User-Agent": user_agent}
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        raise RuntimeError(f"Failed to retrieve content from {url}: {e}")

    # write response to file
    filename = '/mnt/data/scraped_output.txt'
    try:
        with open(filename, 'w', encoding='utf-8') as file:
            file.write(response.text)
        print(f"Response text has been written to {filename}")
    except Exception as e:
        msg = f"Unable to write response text to {filename}: {e}"
        raise RuntimeError(msg)

    return filename

html = scrape_url('%s')

"""
