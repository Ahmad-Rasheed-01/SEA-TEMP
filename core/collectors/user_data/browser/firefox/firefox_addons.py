"""Firefox add-ons and extensions collection module.

This module provides Firefox add-ons, extensions, and plugins data collection functionality.
"""

import os
import json
import sqlite3
from typing import Dict, Any
from datetime import datetime
from infrastructure.general.time_utils import TimeUtils
from infrastructure.logging import get_logger
from ..browser_utils import safe_sqlite_connect


def collect_addons(profile_path: str) -> Dict[str, Any]:
    """Collect Firefox add-ons and extensions.
    
    Args:
        profile_path (str): Path to the Firefox profile directory
        
    Returns:
        Dict containing add-ons and extensions data
    """
    logger = get_logger()
    addons_data = {
        "extensions": [],
        "themes": [],
        "plugins": [],
        "totalAddons": 0,
        "collectionStatus": "success",
        "collectionTimestamp": TimeUtils.get_unix_timestamp()
    }
    
    # Check for extensions.json (newer Firefox versions)
    extensions_json = os.path.join(profile_path, "extensions.json")
    if os.path.exists(extensions_json):
        try:
            with open(extensions_json, 'r', encoding='utf-8') as f:
                extensions_data = json.load(f)
                
            if 'addons' in extensions_data:
                for addon in extensions_data['addons']:
                    # Safely handle nested dictionary access
                    default_locale = addon.get('defaultLocale') or {}
                    user_permissions = addon.get('userPermissions') or {}
                    
                    addon_info = {
                        "id": addon.get('id', 'unknown'),
                        "name": default_locale.get('name', 'Unknown'),
                        "version": addon.get('version', 'unknown'),
                        "type": addon.get('type', 'unknown'),
                        "enabled": addon.get('active', False),
                        "installDate": addon.get('installDate'),
                        "updateDate": addon.get('updateDate'),
                        "description": default_locale.get('description', ''),
                        "permissions": user_permissions.get('permissions', []),
                        "origins": user_permissions.get('origins', []),
                        "source": "extensions_json"
                    }
                    
                    if addon_info['type'] == 'extension':
                        addons_data['extensions'].append(addon_info)
                    elif addon_info['type'] == 'theme':
                        addons_data['themes'].append(addon_info)
                    else:
                        addons_data['plugins'].append(addon_info)
                        
                logger.info(f"Loaded {len(extensions_data.get('addons', []))} add-ons from extensions.json")
                        
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Error reading extensions.json from {profile_path}: {e}")
            addons_data["collectionStatus"] = f"extensions_json_error: {str(e)}"
    
    # Check addons.sqlite (older Firefox versions)
    addons_db = os.path.join(profile_path, "addons.sqlite")
    if os.path.exists(addons_db):
        conn = safe_sqlite_connect(addons_db)
        if conn:
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, name, version, type, active, installDate, updateDate
                    FROM addon
                """)
                
                rows = cursor.fetchall()
                for row in rows:
                    addon_info = {
                        "id": row[0],
                        "name": row[1] or "Unknown",
                        "version": row[2] or "unknown",
                        "type": row[3] or "unknown",
                        "enabled": bool(row[4]),
                        "installDate": row[5],
                        "updateDate": row[6],
                        "source": "addons_sqlite"
                    }
                    
                    if addon_info['type'] == 'extension':
                        addons_data['extensions'].append(addon_info)
                    elif addon_info['type'] == 'theme':
                        addons_data['themes'].append(addon_info)
                    else:
                        addons_data['plugins'].append(addon_info)
                        
                logger.info(f"Loaded {len(rows)} add-ons from addons.sqlite")
                        
            except sqlite3.Error as e:
                logger.error(f"Error reading addons database from {profile_path}: {e}")
                if addons_data["collectionStatus"] == "success":
                    addons_data["collectionStatus"] = f"addons_db_error: {str(e)}"
            finally:
                conn.close()
    
    # Check for extension directories
    extensions_dir = os.path.join(profile_path, "extensions")
    if os.path.exists(extensions_dir):
        try:
            for item in os.listdir(extensions_dir):
                item_path = os.path.join(extensions_dir, item)
                if os.path.isdir(item_path):
                    # Check for manifest.json in extension directory
                    manifest_path = os.path.join(item_path, "manifest.json")
                    if os.path.exists(manifest_path):
                        try:
                            with open(manifest_path, 'r', encoding='utf-8') as f:
                                manifest = json.load(f)
                                
                            addon_info = {
                                "id": item,
                                "name": manifest.get('name', 'Unknown'),
                                "version": manifest.get('version', 'unknown'),
                                "type": "extension",
                                "description": manifest.get('description', ''),
                                "permissions": manifest.get('permissions', []),
                                "source": "extension_directory"
                            }
                            
                            # Avoid duplicates
                            if not any(ext['id'] == addon_info['id'] for ext in addons_data['extensions']):
                                addons_data['extensions'].append(addon_info)
                                
                        except (json.JSONDecodeError, IOError) as e:
                            logger.warning(f"Error reading manifest for extension {item}: {e}")
                            
        except OSError as e:
            logger.warning(f"Error accessing extensions directory: {e}")
    
    addons_data["totalAddons"] = (len(addons_data['extensions']) + 
                                  len(addons_data['themes']) + 
                                  len(addons_data['plugins']))
    
    logger.info(f"Collected {addons_data['totalAddons']} add-ons from {profile_path}")
    return addons_data