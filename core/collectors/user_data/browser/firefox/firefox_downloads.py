"""Firefox downloads collection module.

This module provides Firefox downloads history data collection functionality.
"""

import os
import sqlite3
from typing import Dict, Any
from datetime import datetime
from infrastructure.general.time_utils import TimeUtils
from infrastructure.logging import get_logger
from ..browser_utils import convert_timestamp, safe_sqlite_connect


def collect_downloads(profile_path: str) -> Dict[str, Any]:
    """Collect Firefox downloads history.
    
    Args:
        profile_path (str): Path to the Firefox profile directory
        
    Returns:
        Dict containing downloads data
    """
    logger = get_logger()
    downloads_data = {
        "entries": [],
        "totalDownloads": 0,
        "collectionStatus": "success",
        "collectionTimestamp": TimeUtils.get_unix_timestamp()
    }
    
    places_db = os.path.join(profile_path, "places.sqlite")
    conn = safe_sqlite_connect(places_db)
    
    if not conn:
        downloads_data["collectionStatus"] = "database_not_accessible"
        logger.warning(f"Cannot access places.sqlite in {profile_path}")
        return downloads_data
    
    try:
        cursor = conn.cursor()
        
        # Query for downloads from annotations
        cursor.execute("""
            SELECT 
                a.content as file_path,
                p.url as source_url,
                p.title,
                p.last_visit_date,
                attr.name as annotation_type
            FROM moz_annos a
            JOIN moz_places p ON a.place_id = p.id
            JOIN moz_anno_attributes attr ON a.anno_attribute_id = attr.id
            WHERE attr.name LIKE '%download%' OR attr.name LIKE '%destinationFileURI%'
            ORDER BY p.last_visit_date DESC
        """)
        
        rows = cursor.fetchall()
        
        for row in rows:
            entry = {
                "filePath": row[0],
                "sourceUrl": row[1],
                "title": row[2] or "Unknown",
                "downloadDate": convert_timestamp(row[3], 'microseconds') if row[3] else None,
                "annotationType": row[4]
            }
            downloads_data["entries"].append(entry)
        
        downloads_data["totalDownloads"] = len(downloads_data["entries"])
        logger.info(f"Collected {downloads_data['totalDownloads']} download entries from {profile_path}")
        
    except sqlite3.Error as e:
        logger.error(f"Error reading Firefox downloads from {profile_path}: {e}")
        downloads_data["collectionStatus"] = f"error: {str(e)}"
    except Exception as e:
        logger.error(f"Unexpected error collecting Firefox downloads: {e}")
        downloads_data["collectionStatus"] = f"unexpected_error: {str(e)}"
    finally:
        conn.close()
    
    # Also check for downloads.sqlite (newer Firefox versions)
    downloads_db = os.path.join(profile_path, "downloads.sqlite")
    if os.path.exists(downloads_db):
        conn2 = safe_sqlite_connect(downloads_db)
        if conn2:
            try:
                cursor2 = conn2.cursor()
                cursor2.execute("""
                    SELECT name, source, target, startTime, endTime, state, referrer
                    FROM moz_downloads
                    ORDER BY startTime DESC
                """)
                
                rows2 = cursor2.fetchall()
                for row in rows2:
                    entry = {
                        "fileName": row[0],
                        "sourceUrl": row[1],
                        "targetPath": row[2],
                        "startTime": convert_timestamp(row[3], 'microseconds') if row[3] else None,
                        "endTime": convert_timestamp(row[4], 'microseconds') if row[4] else None,
                        "state": row[5],
                        "referrer": row[6],
                        "source": "downloads_db"
                    }
                    downloads_data["entries"].append(entry)
                    
                downloads_data["totalDownloads"] = len(downloads_data["entries"])
                logger.info(f"Added downloads from downloads.sqlite, total: {downloads_data['totalDownloads']}")
                
            except sqlite3.Error as e:
                logger.error(f"Error reading downloads.sqlite: {e}")
            finally:
                conn2.close()
    
    return downloads_data