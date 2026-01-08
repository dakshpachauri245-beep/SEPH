#!/usr/bin/env python3
"""Debug script to test the enhanced scraper."""

import requests
from bs4 import BeautifulSoup
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_html_scraping():
    """Test scraping the HTML page directly."""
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
        
        # Test different selectors
        selectors = [
            'a.result__a',
            '.result__title a',
            'h2.result__title a',
            'a[rel="nofollow"]',
            '.result__url',
            'a[href^="http"]:not([href*="duckduckgo.com"])',
        ]
        
        for selector in selectors:
            links = soup.select(selector)
            logger.info(f"Selector '{selector}': Found {len(links)} links")
            
            if links:
                for i, link in enumerate(links[:3]):  # Show first 3
                    href = link.get('href', '')
                    text = link.get_text(strip=True)
                    logger.info(f"  Link {i+1}: href='{href[:100]}...', text='{text[:100]}...'")
        
        # Look for result containers
        result_containers = soup.find_all('div', class_='result')
        logger.info(f"Found {len(result_containers)} result containers")
        
        if result_containers:
            for i, container in enumerate(result_containers[:2]):  # Show first 2
                title_link = container.find('a', class_='result__a')
                snippet_link = container.find('a', class_='result__snippet')
                
                if title_link:
                    logger.info(f"  Container {i+1}:")
                    logger.info(f"    Title: {title_link.get_text(strip=True)}")
                    logger.info(f"    URL: {title_link.get('href', '')}")
                    if snippet_link:
                        logger.info(f"    Snippet: {snippet_link.get_text(strip=True)}")
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    test_html_scraping()