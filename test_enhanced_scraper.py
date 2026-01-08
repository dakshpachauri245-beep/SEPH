#!/usr/bin/env python3

import sys
sys.path.append('/Users/surabhi/Desktop/search bubble ')

from enhanced_scraper import DuckDuckGoScraper
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_enhanced_scraper():
    """Test the enhanced scraper directly."""
    scraper = DuckDuckGoScraper()
    
    query = "test"
    logger.info(f"Testing enhanced scraper with query: {query}")
    
    try:
        results = scraper.scrape_with_fallback(query, max_results=5)
        logger.info(f"Found {len(results)} results")
        
        for i, result in enumerate(results[:3]):
            logger.info(f"Result {i+1}:")
            logger.info(f"  Title: {result.get('title', 'N/A')}")
            logger.info(f"  URL: {result.get('url', 'N/A')}")
            logger.info(f"  Snippet: {result.get('snippet', 'N/A')}")
            logger.info(f"  Source: {result.get('source', 'N/A')}")
            
    except Exception as e:
        logger.error(f"Error testing enhanced scraper: {e}", exc_info=True)

if __name__ == "__main__":
    test_enhanced_scraper()