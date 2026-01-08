#!/usr/bin/env python3
"""
Enhanced DuckDuckGo scraper with multiple bypass strategies.
Uses BeautifulSoup to scrape query pages directly.
"""

import requests
import time
import random
import json
import re
from urllib.parse import quote_plus
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)

class DuckDuckGoScraper:
    def __init__(self):
        self.session = requests.Session()
        self.setup_session()
    
    def setup_session(self):
        """Configure session with realistic browser settings."""
        # Use minimal, realistic browser headers (matching debug_simple.py which works)
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9',
            # Note: Removed 'Accept-Encoding': 'gzip, deflate, br' - requests handles this automatically
            # Note: Removed Sec-Fetch-* headers - these can trigger bot detection
            'Referer': 'https://duckduckgo.com/',
        })
    
    def get_random_user_agent(self):
        """Get a realistic user agent."""
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0',
        ]
        return random.choice(user_agents)
    
    def scrape_query_page(self, query: str, max_results: int = 10):
        """
        Scrape the DuckDuckGo HTML query page using BeautifulSoup.
        Uses the HTML endpoint which is less likely to be blocked.
        """
        logger.info(f"Scraping HTML query page for: {query}")
        
        # Use the HTML endpoint specifically (less likely to be blocked)
        query_url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
        
        # Set user agent
        self.session.headers['User-Agent'] = self.get_random_user_agent()
        
        # Add referrer to appear more legitimate
        self.session.headers['Referer'] = 'https://duckduckgo.com/'
        
        try:
            # Initial delay to appear human
            delay = random.uniform(1.5, 3.5)
            logger.info(f"Waiting {delay:.1f} seconds before request...")
            time.sleep(delay)
            
            # Get the main search page
            response = self.session.get(query_url, timeout=30)
            response.raise_for_status()
            
            logger.info(f"Response status: {response.status_code}, length: {len(response.text)}")
            
            # Parse with BeautifulSoup
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Debug: Check what we got
            logger.info(f"HTML title: {soup.title.string if soup.title else 'No title'}")
            
            all_links = soup.find_all('a', href=True)
            logger.info(f"Total links in HTML: {len(all_links)}")
            
            # Show first few links for debugging
            for i, link in enumerate(all_links[:5]):
                href = link.get('href', '')
                text = link.get_text(strip=True)[:30]
                logger.info(f"Link {i+1}: href='{href}', text='{text}'")
            
            # Look for search results in different possible containers
            results = []
            
            # Strategy 1: Look for result links specifically on DuckDuckGo HTML page
            # The HTML page has a specific structure with result classes
            html_selectors = [
                'a.result__a',  # Main result links - this is the key selector!
                '.result__title a',
                'h2.result__title a',
                'a[rel="nofollow"]',  # Results with nofollow
                '.result__url',  # URL elements
                'a[href^="http"]:not([href*="duckduckgo.com"])',  # External links
            ]
            
            for selector in html_selectors:
                links = soup.select(selector)
                if links:
                    logger.info(f"Found {len(links)} links with selector: {selector}")
                    results.extend(self.extract_results_from_html_links(links, max_results))
                    if len(results) >= max_results:
                        break
            
            # Strategy 2: Look for DuckDuckGo redirect links (which contain the actual results)
            if not results:
                redirect_links = soup.find_all('a', href=re.compile(r'//duckduckgo\.com/l/\?uddg='))
                logger.info(f"Found {len(redirect_links)} DuckDuckGo redirect links")
                results.extend(self.extract_results_from_html_links(redirect_links, max_results))
            
            # Strategy 3: Look for JSON data embedded in the page
            if not results:
                json_data = self.extract_json_from_page(soup)
                if json_data:
                    results.extend(self.parse_json_results(json_data, max_results))
            
            # Remove duplicates and limit results
            unique_results = []
            seen_urls = set()
            for result in results:
                if result['url'] not in seen_urls and len(unique_results) < max_results:
                    unique_results.append(result)
                    seen_urls.add(result['url'])
            
            logger.info(f"Extracted {len(unique_results)} unique results")
            return unique_results
            
        except Exception as e:
            logger.error(f"Error scraping query page: {e}")
            return []
    
    def extract_results_from_html_links(self, links, max_results):
        """Extract search results from HTML page link elements."""
        results = []
        
        for link in links[:max_results * 2]:  # Get extra to account for duplicates
            try:
                url = link.get('href', '')
                if not url or url.startswith('#'):
                    continue
                
                # Handle protocol-relative URLs first (//duckduckgo.com/l/...)
                if url.startswith('//'):
                    url = 'https:' + url
                
                # For HTML pages, URLs are DuckDuckGo redirect URLs
                # Format: https://duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.example.com%2F&rut=...
                if '/l/?' in url and 'uddg=' in url:
                    # Extract actual URL from DuckDuckGo redirect
                    match = re.search(r'uddg=([^&]+)', url)
                    if match:
                        import urllib.parse
                        # Decode the URL-encoded actual URL
                        url = urllib.parse.unquote(match.group(1))
                    else:
                        continue  # Skip if we can't extract the real URL
                elif 'duckduckgo.com' in url:
                    # Skip other DuckDuckGo internal URLs (navigation, etc.)
                    continue
                elif url.startswith('/') and not url.startswith('//'):
                    # Relative URLs - skip these as they're internal DuckDuckGo links
                    continue
                
                # Validate the URL is external and well-formed
                if not url.startswith('http://') and not url.startswith('https://'):
                    continue
                
                # Get title from the link text or nearby elements
                title = self.extract_title_from_html_link(link)
                snippet = self.extract_snippet_from_html_link(link)
                
                if title and url and len(title) > 2:
                    results.append({
                        'title': title,
                        'url': url,
                        'snippet': snippet or 'No description available',
                        'source': 'DuckDuckGo HTML'
                    })
                    
            except Exception as e:
                logger.debug(f"Error extracting result from HTML link: {e}")
                continue
        
        return results
    
    def extract_title_from_html_link(self, link):
        """Extract title from HTML page link element."""
        # For DuckDuckGo HTML results, the title is the link text itself
        title = link.get_text(strip=True)
        
        # If link text is too short or empty, try parent elements
        if not title or len(title) < 3:
            parent = link.parent
            if parent and parent.name == 'h2':
                # If link is inside h2.result__title, get text from the h2
                title = parent.get_text(strip=True)
            else:
                # Look for heading elements in ancestors
                for heading in link.find_parents(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
                    heading_text = heading.get_text(strip=True)
                    if len(heading_text) > 3:
                        title = heading_text
                        break
        
        return title if title and len(title) > 2 else None
    
    def extract_snippet_from_html_link(self, link):
        """Extract snippet/description from HTML page link element."""
        snippet = ''
        
        # Try to find snippet in parent result container
        parent = link.find_parent('div', class_=re.compile(r'result'))
        if parent:
            # Look for snippet in common classes
            snippet_elem = parent.find(class_=re.compile(r'snippet|description|abstract|result__snippet'))
            if snippet_elem:
                snippet = snippet_elem.get_text(strip=True)
            
            # Also try looking for any div/span with substantial text in the parent
            if not snippet:
                for elem in parent.find_all(['div', 'span', 'p']):
                    text = elem.get_text(strip=True)
                    # Look for text that's not just the title/URL and has reasonable length
                    if len(text) > 30 and len(text) < 500:
                        snippet = text
                        break
        
        # Fallback: look for nearby text elements
        if not snippet:
            next_sibling = link.find_next_sibling()
            if next_sibling and next_sibling.name in ['p', 'div', 'span']:
                snippet = next_sibling.get_text(strip=True)
        
        # Clean up snippet
        if snippet:
            snippet = ' '.join(snippet.split())  # Normalize whitespace
        
        return snippet[:300] if snippet else ''  # Limit length
    
    def extract_results_from_links(self, links, max_results):
        """Extract search results from link elements."""
        results = []
        
        for link in links[:max_results * 2]:  # Get extra to account for duplicates
            try:
                url = link.get('href', '')
                if not url or url.startswith('#') or 'duckduckgo.com' in url:
                    continue
                
                # Clean up URL (remove DuckDuckGo redirects)
                if url.startswith('/l/?'):
                    # Extract actual URL from redirect
                    match = re.search(r'uddg=([^&]+)', url)
                    if match:
                        import urllib.parse
                        url = urllib.parse.unquote(match.group(1))
                elif url.startswith('//'):
                    url = 'https:' + url
                elif url.startswith('/'):
                    url = 'https://duckduckgo.com' + url
                
                # Get title and snippet
                title = self.extract_title_from_link(link)
                snippet = self.extract_snippet_from_link(link)
                
                if title and url:
                    results.append({
                        'title': title,
                        'url': url,
                        'snippet': snippet or 'No description available',
                        'source': 'DuckDuckGo'
                    })
                    
            except Exception as e:
                logger.debug(f"Error extracting result from link: {e}")
                continue
        
        return results
    
    def extract_title_from_link(self, link):
        """Extract title from link element."""
        # Try different strategies to get title
        title = link.get_text(strip=True)
        
        if not title or len(title) < 3:
            # Look for title in parent elements
            parent = link.parent
            if parent:
                # Check for heading elements
                for heading in parent.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
                    heading_text = heading.get_text(strip=True)
                    if len(heading_text) > 3:
                        title = heading_text
                        break
                
                # If still no title, look for any text in parent
                if not title or len(title) < 3:
                    parent_text = parent.get_text(strip=True)
                    if len(parent_text) > 3 and len(parent_text) < 200:
                        title = parent_text
        
        return title if title and len(title) > 3 else None
    
    def extract_snippet_from_link(self, link):
        """Extract snippet/description from link element."""
        snippet = None
        
        # Look for snippet in sibling or parent elements
        parent = link.parent
        if parent:
            # Look for common snippet containers
            for selector in ['.snippet', '.result__snippet', '.result__body', 'p', 'div']:
                sibling = parent.find_next_sibling(selector) or parent.find(selector)
                if sibling:
                    text = sibling.get_text(strip=True)
                    if len(text) > 20 and len(text) < 500:
                        snippet = text
                        break
        
        return snippet
    
    def extract_json_from_page(self, soup):
        """Extract JSON data embedded in the page."""
        try:
            # Look for JSON in script tags
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string:
                    # Look for JSON-like data
                    json_match = re.search(r'\{.*\}', script.string, re.DOTALL)
                    if json_match:
                        try:
                            return json.loads(json_match.group())
                        except:
                            continue
            
            # Look for data attributes
            data_elements = soup.find_all(attrs={'data': True})
            for element in data_elements:
                try:
                    return json.loads(element.get('data', ''))
                except:
                    continue
                    
        except Exception as e:
            logger.debug(f"Error extracting JSON: {e}")
        
        return None
    
    def parse_json_results(self, json_data, max_results):
        """Parse search results from JSON data."""
        results = []
        
        try:
            # Look for common JSON structures that contain search results
            if isinstance(json_data, dict):
                # Look for results in various possible keys
                for key in ['results', 'data', 'items', 'hits']:
                    if key in json_data and isinstance(json_data[key], list):
                        for item in json_data[key][:max_results]:
                            result = self.parse_json_result_item(item)
                            if result:
                                results.append(result)
                        break
        except Exception as e:
            logger.debug(f"Error parsing JSON results: {e}")
        
        return results
    
    def parse_json_result_item(self, item):
        """Parse a single result item from JSON."""
        try:
            if isinstance(item, dict):
                title = item.get('title', '') or item.get('name', '') or item.get('heading', '')
                url = item.get('url', '') or item.get('link', '') or item.get('href', '')
                snippet = item.get('snippet', '') or item.get('description', '') or item.get('text', '')
                
                if title and url:
                    return {
                        'title': title,
                        'url': url,
                        'snippet': snippet or 'No description available',
                        'source': 'DuckDuckGo'
                    }
        except Exception as e:
            logger.debug(f"Error parsing JSON result item: {e}")
        
        return None
    
    def scrape_with_fallback(self, query: str, max_results: int = 10):
        """
        Main scraping function with multiple fallback strategies.
        """
        logger.info(f"Starting enhanced scrape for: {query}")
        
        # Strategy 1: Scrape the main query page
        results = self.scrape_query_page(query, max_results)
        
        if results:
            return results
        
        # Strategy 2: Try alternative endpoints
        logger.info("Trying alternative scraping strategies...")
        
        alternative_urls = [
            f"https://html.duckduckgo.com/html/?q={quote_plus(query)}",
            f"https://lite.duckduckgo.com/lite/?q={quote_plus(query)}",
        ]
        
        for alt_url in alternative_urls:
            try:
                logger.info(f"Trying alternative URL: {alt_url}")
                time.sleep(random.uniform(2.0, 4.0))
                
                response = self.session.get(alt_url, timeout=30)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Extract results from alternative page
                alt_results = self.extract_results_from_alternative_page(soup, max_results)
                if alt_results:
                    return alt_results
                    
            except Exception as e:
                logger.error(f"Alternative scraping failed: {e}")
                continue
        
        logger.warning("All scraping strategies failed")
        return []
    
    def extract_results_from_alternative_page(self, soup, max_results):
        """Extract results from alternative DuckDuckGo pages (HTML/Lite)."""
        results = []
        
        try:
            # Look for result links in alternative page structure
            links = soup.find_all('a', href=True)
            
            for link in links[:max_results * 3]:
                url = link['href']
                
                # Skip internal links and non-HTTP links
                if (url.startswith('#') or 
                    'duckduckgo.com' in url or 
                    not url.startswith('http')):
                    continue
                
                title = self.extract_title_from_link(link)
                if title:
                    results.append({
                        'title': title,
                        'url': url,
                        'snippet': self.extract_snippet_from_link(link) or 'No description available',
                        'source': 'DuckDuckGo'
                    })
                    
                    if len(results) >= max_results:
                        break
        
        except Exception as e:
            logger.error(f"Error extracting from alternative page: {e}")
        
        return results

# Global scraper instance
_scraper = DuckDuckGoScraper()

def scrape_ddg_enhanced(query: str, max_results: int = 10):
    """
    Enhanced DuckDuckGo scraper with multiple bypass strategies.
    This is the main function to be imported and used.
    """
    return _scraper.scrape_with_fallback(query, max_results)

if __name__ == "__main__":
    # Test the scraper
    logging.basicConfig(level=logging.INFO)
    
    test_queries = ["python programming", "machine learning", "artificial intelligence"]
    
    for query in test_queries:
        print(f"\nTesting query: {query}")
        results = scrape_ddg_enhanced(query, max_results=5)
        
        print(f"Found {len(results)} results:")
        for i, result in enumerate(results, 1):
            print(f"{i}. {result['title']}")
            print(f"   URL: {result['url']}")
            print(f"   Snippet: {result['snippet'][:100]}...")
            print()