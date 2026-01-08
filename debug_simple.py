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

def debug_simple_request():
    """Make a simple request to see what's happening."""
    query = "test"
    url = f"https://html.duckduckgo.com/html/?q={query}"
    
    headers = {
        'User-Agent': get_random_user_agent(),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://duckduckgo.com/',
    }
    
    try:
        logger.info(f"Making simple request to: {url}")
        response = requests.get(url, headers=headers, timeout=30)
        
        logger.info(f"Status: {response.status_code}")
        logger.info(f"Content-Length: {len(response.content)}")
        logger.info(f"Text-Length: {len(response.text)}")
        logger.info(f"Encoding: {response.encoding}")
        logger.info(f"Content-Type: {response.headers.get('content-type', 'unknown')}")
        logger.info(f"Content-Encoding: {response.headers.get('content-encoding', 'none')}")
        
        # Check if content is readable
        if len(response.text) > 100:
            logger.info(f"First 200 chars: {response.text[:200]}")
        else:
            logger.info(f"Full text: {response.text}")
            
        # Try to parse with BeautifulSoup
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Look for all links
        all_links = soup.find_all('a', href=True)
        logger.info(f"Total links found: {len(all_links)}")
        
        # Look for redirect links
        redirect_links = soup.find_all('a', href=re.compile(r'//duckduckgo\.com/l/\?uddg='))
        logger.info(f"Redirect links found: {len(redirect_links)}")
        
        # Show first few links
        for i, link in enumerate(all_links[:5]):
            href = link.get('href', '')
            text = link.get_text(strip=True)[:50]
            logger.info(f"Link {i+1}: href='{href}', text='{text}'")
            
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)

if __name__ == "__main__":
    import re
    debug_simple_request()