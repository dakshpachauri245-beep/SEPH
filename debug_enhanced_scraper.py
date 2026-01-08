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

def debug_enhanced_scraper_logic():
    """Debug the exact logic used by enhanced scraper."""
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
        
        # Parse with BeautifulSoup
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Strategy 1: Look for result links specifically on DuckDuckGo HTML page
        html_selectors = [
            'a.result__a',  # Main result links - this is the key selector!
            '.result__title a',
            'h2.result__title a',
            'a[rel="nofollow"]',  # Results with nofollow
            '.result__url',  # URL elements
            'a[href^="http"]:not([href*="duckduckgo.com"])',  # External links
        ]
        
        results = []
        for selector in html_selectors:
            links = soup.select(selector)
            if links:
                logger.info(f"Found {len(links)} links with selector: {selector}")
                # Show first few links
                for i, link in enumerate(links[:3]):
                    href = link.get('href', '')
                    text = link.get_text(strip=True)[:50]
                    logger.info(f"  Link {i+1}: href='{href}', text='{text}'")
                break
        
        # Strategy 2: Look for DuckDuckGo redirect links
        redirect_links = soup.find_all('a', href=re.compile(r'//duckduckgo\.com/l/\?uddg='))
        logger.info(f"Found {len(redirect_links)} DuckDuckGo redirect links")
        
        # Show first few redirect links
        for i, link in enumerate(redirect_links[:3]):
            href = link.get('href', '')
            text = link.get_text(strip=True)[:50]
            logger.info(f"  Redirect {i+1}: href='{href}', text='{text}'")
            
    except Exception as e:
        logger.error(f"Error debugging enhanced scraper: {e}", exc_info=True)

if __name__ == "__main__":
    import re
    import time
    debug_enhanced_scraper_logic()