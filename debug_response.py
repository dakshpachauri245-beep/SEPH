#!/usr/bin/env python3

import requests
from bs4 import BeautifulSoup
import random
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_random_user_agent():
    """Get a realistic user agent."""
    user_agents = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    ]
    return random.choice(user_agents)

def debug_response_content():
    """Debug the response content to see what's happening."""
    query = "test"
    query_url = f"https://html.duckduckgo.com/html/?q={query}"
    
    session = requests.Session()
    
    # Set up headers like the enhanced scraper
    session.headers.update({
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'Cache-Control': 'max-age=0',
    })
    
    # Set user agent
    session.headers['User-Agent'] = get_random_user_agent()
    session.headers['Referer'] = 'https://duckduckgo.com/'
    
    try:
        # Initial delay to appear human
        delay = random.uniform(1.5, 3.5)
        logger.info(f"Waiting {delay:.1f} seconds before request...")
        time.sleep(delay)
        
        # Get the main search page
        logger.info(f"Fetching: {query_url}")
        response = session.get(query_url, timeout=30)
        response.raise_for_status()
        
        logger.info(f"Response status: {response.status_code}")
        logger.info(f"Response length: {len(response.text)} characters")
        logger.info(f"Content-Type: {response.headers.get('content-type', 'unknown')}")
        logger.info(f"Content-Encoding: {response.headers.get('content-encoding', 'none')}")
        
        # Save response to file for inspection (use raw text)
        with open('/Users/surabhi/Desktop/search bubble /response_debug.html', 'w', encoding='utf-8') as f:
            f.write(response.text)
        
        # Parse with BeautifulSoup
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Look for all links
        all_links = soup.find_all('a', href=True)
        logger.info(f"Total links found: {len(all_links)}")
        
        # Show first few links
        for i, link in enumerate(all_links[:10]):
            href = link.get('href', '')
            text = link.get_text(strip=True)[:50]
            logger.info(f"Link {i+1}: href='{href}', text='{text}'")
            
    except Exception as e:
        logger.error(f"Error debugging response: {e}", exc_info=True)

if __name__ == "__main__":
    import time
    debug_response_content()