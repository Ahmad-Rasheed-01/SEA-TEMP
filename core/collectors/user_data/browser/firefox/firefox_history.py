"""Firefox browsing history collection module.

This module provides Firefox browsing history data collection functionality.
"""

import os
import sqlite3
from typing import Dict, Any
from datetime import datetime
from infrastructure.general.time_utils import TimeUtils
from infrastructure.logging import get_logger
from ..browser_utils import convert_timestamp, safe_sqlite_connect


def collect_browsing_history(profile_path: str) -> Dict[str, Any]:
    """Collect Firefox browsing history.
    
    Args:
        profile_path (str): Path to the Firefox profile directory
        
    Returns:
        Dict containing browsing history data
    """
    logger = get_logger()
    history_data = {
        "entries": [],
        "totalEntries": 0,
        "collectionStatus": "success",
        "collectionTimestamp": TimeUtils.get_unix_timestamp()
    }
    
    places_db = os.path.join(profile_path, "places.sqlite")
    conn = safe_sqlite_connect(places_db)
    
    if not conn:
        history_data["collectionStatus"] = "database_not_accessible"
        logger.warning(f"Cannot access places.sqlite in {profile_path}")
        return history_data
    
    try:
        cursor = conn.cursor()
        
        # Enhanced history query with more details
        cursor.execute("""
            SELECT 
                p.url,
                p.title,
                p.last_visit_date,
                p.visit_count,
                p.typed,
                p.hidden,
                p.frecency,
                h.visit_date,
                h.visit_type,
                h.from_visit
            FROM moz_places p
            LEFT JOIN moz_historyvisits h ON p.id = h.place_id
            WHERE p.last_visit_date IS NOT NULL
            ORDER BY p.last_visit_date DESC
            LIMIT 10000
        """)
        
        rows = cursor.fetchall()
        
        for row in rows:
            entry = {
                "url": row[0],
                "title": row[1] or "No Title",
                "lastVisit": convert_timestamp(row[2], 'microseconds') if row[2] else None,
                "visitCount": row[3] or 0,
                "typed": bool(row[4]),
                "hidden": bool(row[5]),
                "frecency": row[6] or 0,
                "visitDate": convert_timestamp(row[7], 'microseconds') if row[7] else None,
                "visitType": row[8],
                "fromVisit": row[9]
            }
            history_data["entries"].append(entry)
        
        history_data["totalEntries"] = len(history_data["entries"])
        logger.info(f"Collected {history_data['totalEntries']} history entries from {profile_path}")
        
    except sqlite3.Error as e:
        logger.error(f"Error reading Firefox history from {profile_path}: {e}")
        history_data["collectionStatus"] = f"error: {str(e)}"
    except Exception as e:
        logger.error(f"Unexpected error collecting Firefox history: {e}")
        history_data["collectionStatus"] = f"unexpected_error: {str(e)}"
    finally:
        conn.close()
    
    return history_data