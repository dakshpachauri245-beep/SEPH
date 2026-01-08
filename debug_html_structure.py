#!/usr/bin/env python3

import requests
from bs4 import BeautifulSoup
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def debug_html_structure():
    """Debug the HTML structure to see what we're working with."""
    query = "test"
    url = f"https://html.duckduckgo.com/html/?q={query}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://duckduckgo.com/',
    }
    
    try:
        logger.info(f"Fetching: {url}")
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Look for all links with href containing duckduckgo.com
        all_links = soup.find_all('a', href=True)
        logger.info(f"Total links found: {len(all_links)}")
        
        # Look specifically for redirect links
        redirect_links = soup.find_all('a', href=re.compile(r'//duckduckgo\.com/l/\?uddg='))
        logger.info(f"Redirect links with regex: {len(redirect_links)}")
        
        # Try a simpler regex
        simple_redirect = soup.find_all('a', href=re.compile(r'duckduckgo\.com/l/\?uddg='))
        logger.info(f"Simple redirect links: {len(simple_redirect)}")
        
        # Look for any links containing uddg
        uddg_links = soup.find_all('a', href=re.compile(r'uddg='))
        logger.info(f"Links with uddg parameter: {len(uddg_links)}")
        
        # Show first few links
        for i, link in enumerate(all_links[:5]):
            href = link.get('href', '')
            text = link.get_text(strip=True)[:50]
            logger.info(f"Link {i+1}: href='{href}', text='{text}'")
            
    except Exception as e:
        logger.error(f"Error debugging HTML: {e}", exc_info=True)

if __name__ == "__main__":
    import re
    debug_html_structure()