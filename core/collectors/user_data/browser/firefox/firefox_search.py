"""Firefox search history collection module.

This module provides Firefox search and form history data collection functionality.
"""

import os
import sqlite3
from typing import Dict, Any
from datetime import datetime
from infrastructure.general.time_utils import TimeUtils
from infrastructure.logging import get_logger
from ..browser_utils import convert_timestamp, safe_sqlite_connect


def collect_search_history(profile_path: str) -> Dict[str, Any]:
    """Collect Firefox search and form history.
    
    Args:
        profile_path (str): Path to the Firefox profile directory
        
    Returns:
        Dict containing search and form history data
    """
    logger = get_logger()
    search_data = {
        "searchTerms": [],
        "formHistory": [],
        "totalEntries": 0,
        "collectionStatus": "success",
        "collectionTimestamp": TimeUtils.get_unix_timestamp()
    }
    
    formhistory_db = os.path.join(profile_path, "formhistory.sqlite")
    conn = safe_sqlite_connect(formhistory_db)
    
    if not conn:
        search_data["collectionStatus"] = "database_not_accessible"
        logger.warning(f"Cannot access formhistory.sqlite in {profile_path}")
        return search_data
    
    try:
        cursor = conn.cursor()
        
        # Get form history entries
        cursor.execute("""
            SELECT fieldname, value, timesUsed, firstUsed, lastUsed
            FROM moz_formhistory
            ORDER BY lastUsed DESC
        """)
        
        rows = cursor.fetchall()
        
        for row in rows:
            entry = {
                "fieldName": row[0],
                "value": row[1],
                "timesUsed": row[2],
                "firstUsed": convert_timestamp(row[3], 'microseconds') if row[3] else None,
                "lastUsed": convert_timestamp(row[4], 'microseconds') if row[4] else None
            }
            
            # Categorize search terms vs form data
            if row[0] and ('search' in row[0].lower() or 'query' in row[0].lower() or 'q' == row[0].lower()):
                search_data["searchTerms"].append(entry)
            else:
                search_data["formHistory"].append(entry)
        
        search_data["totalEntries"] = len(search_data["searchTerms"]) + len(search_data["formHistory"])
        logger.info(f"Collected {search_data['totalEntries']} search/form history entries from {profile_path}")
        
    except sqlite3.Error as e:
        logger.error(f"Error reading Firefox search history from {profile_path}: {e}")
        search_data["collectionStatus"] = f"error: {str(e)}"
    except Exception as e:
        logger.error(f"Unexpected error collecting Firefox search history: {e}")
        search_data["collectionStatus"] = f"unexpected_error: {str(e)}"
    finally:
        conn.close()
    
    # Also check places.sqlite for search engine usage patterns
    places_db = os.path.join(profile_path, "places.sqlite")
    places_conn = safe_sqlite_connect(places_db)
    
    if places_conn:
        try:
            cursor = places_conn.cursor()
            
            # Look for search engine URLs in history
            cursor.execute("""
                SELECT p.url, p.title, p.last_visit_date, p.visit_count
                FROM moz_places p
                WHERE p.url LIKE '%google.com/search%' 
                   OR p.url LIKE '%bing.com/search%'
                   OR p.url LIKE '%yahoo.com/search%'
                   OR p.url LIKE '%duckduckgo.com/?q=%'
                   OR p.url LIKE '%search.yahoo.com%'
                ORDER BY p.last_visit_date DESC
                LIMIT 1000
            """)
            
            search_urls = cursor.fetchall()
            
            for url_row in search_urls:
                # Extract search terms from URL
                url = url_row[0]
                search_term = _extract_search_term_from_url(url)
                
                if search_term:
                    search_entry = {
                        "fieldName": "url_search",
                        "value": search_term,
                        "url": url,
                        "title": url_row[1],
                        "lastUsed": convert_timestamp(url_row[2], 'microseconds') if url_row[2] else None,
                        "visitCount": url_row[3] or 0,
                        "source": "url_history"
                    }
                    
                    # Avoid duplicates
                    if not any(term['value'] == search_term and term.get('source') == 'url_history' 
                              for term in search_data["searchTerms"]):
                        search_data["searchTerms"].append(search_entry)
            
            if search_urls:
                search_data["totalEntries"] = len(search_data["searchTerms"]) + len(search_data["formHistory"])
                logger.info(f"Added {len(search_urls)} search URLs, total entries: {search_data['totalEntries']}")
                
        except sqlite3.Error as e:
            logger.warning(f"Error reading search URLs from places.sqlite: {e}")
        finally:
            places_conn.close()
    
    return search_data


def _extract_search_term_from_url(url: str) -> str:
    """Extract search term from search engine URL.
    
    Args:
        url (str): Search engine URL
        
    Returns:
        str: Extracted search term or empty string
    """
    import urllib.parse
    
    try:
        parsed_url = urllib.parse.urlparse(url)
        query_params = urllib.parse.parse_qs(parsed_url.query)
        
        # Common search parameter names
        search_params = ['q', 'query', 'search', 'p', 'text']
        
        for param in search_params:
            if param in query_params and query_params[param]:
                return urllib.parse.unquote_plus(query_params[param][0])
                
    except Exception:
        pass
    
    return ""