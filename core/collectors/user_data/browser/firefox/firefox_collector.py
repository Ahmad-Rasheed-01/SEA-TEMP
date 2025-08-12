from datetime import datetime
from infrastructure.general.time_utils import TimeUtils
from typing import Dict, Any, List
from infrastructure.logging import get_logger
from ..browser_utils import find_browser_profiles
from .firefox_history import collect_browsing_history
from .firefox_downloads import collect_downloads
from .firefox_addons import collect_addons
from .firefox_search import collect_search_history


def collect_firefox_artifacts() -> Dict[str, Any]:
    """
    Collect all Firefox artifacts including browsing history, downloads, add-ons, and search history.
    
    Returns:
        Dict containing all Firefox artifacts organized by type and profile
    """
    logger = get_logger()
    logger.info("Starting Firefox artifact collection")
    
    # Initialize the main data structure with artifact-specific sections
    firefox_data = {
        # Artifact-specific sections with integrated metadata and errors
        "browsingHistory": {
            "entries": [],
            "totalEntries": 0,
            "profileSources": [],
            "collectionMetadata": {
                "timestamp": TimeUtils.get_unix_timestamp(),
                "artifactType": "browsingHistory",
                "status": "in_progress",
                "profilesProcessed": 0,
                "command": "SELECT p.url, p.title, p.last_visit_date, p.visit_count, p.typed, p.hidden, p.frecency, h.visit_date, h.visit_type, h.from_visit FROM moz_places p LEFT JOIN moz_historyvisits h ON p.id = h.place_id WHERE p.last_visit_date IS NOT NULL ORDER BY p.last_visit_date DESC LIMIT 10000"
            },
            "collectionErrors": []
        },
        "downloads": {
            "entries": [],
            "totalDownloads": 0,
            "profileSources": [],
            "collectionMetadata": {
                "timestamp": TimeUtils.get_unix_timestamp(),
                "artifactType": "downloads",
                "status": "in_progress",
                "profilesProcessed": 0,
                "command": "SELECT url, content, dateTime, startTime, endTime, state, target, tempPath, referrer FROM moz_downloads ORDER BY dateTime DESC"
            },
            "collectionErrors": []
        },
        "addons": {
            "extensions": [],
            "themes": [],
            "plugins": [],
            "totalAddons": 0,
            "profileSources": [],
            "collectionMetadata": {
                "timestamp": TimeUtils.get_unix_timestamp(),
                "artifactType": "addons",
                "status": "in_progress",
                "profilesProcessed": 0,
                "command": "SELECT id, name, version, type, active, installDate, updateDate, sourceURI, defaultLocale FROM addon ORDER BY installDate DESC"
            },
            "collectionErrors": []
        },
        "searchHistory": {
            "searchTerms": [],
            "formHistory": [],
            "totalEntries": 0,
            "profileSources": [],
            "collectionMetadata": {
                "timestamp": TimeUtils.get_unix_timestamp(),
                "artifactType": "searchHistory",
                "status": "in_progress",
                "profilesProcessed": 0,
                "command": "SELECT fieldname, value, timesUsed, firstUsed, lastUsed FROM moz_formhistory ORDER BY lastUsed DESC"
            },
            "collectionErrors": []
        }
    }
    
    try:
        # Detect Firefox profiles
        profiles = find_browser_profiles('firefox')
        
        if not profiles:
            logger.info("No Firefox profiles found")
            # Update all artifact sections to reflect no profiles found
            for artifact_type in ["browsingHistory", "downloads", "addons", "searchHistory"]:
                firefox_data[artifact_type]["collectionMetadata"]["status"] = "no_profiles_found"
                firefox_data[artifact_type]["collectionErrors"].append({
                    "error": "No Firefox profiles found on the system",
                    "timestamp": TimeUtils.get_unix_timestamp()
                })
            return firefox_data
        
        # Collect data from each profile
        for profile_info in profiles:
            profile_path = profile_info['profile_path']
            profile_name = profile_info['profile_name']
            
            logger.info(f"Processing Firefox profile: {profile_name}")
            
            # Collect browsing history with error handling
            try:
                browsing_history = collect_browsing_history(profile_path)
                firefox_data["browsingHistory"]["collectionMetadata"]["profilesProcessed"] += 1
            except Exception as e:
                logger.error(f"Error collecting browsing history from profile {profile_name}: {e}")
                firefox_data["browsingHistory"]["collectionErrors"].append({
                    "profile": profile_name,
                    "profilePath": profile_path,
                    "error": str(e),
                    "timestamp": TimeUtils.get_unix_timestamp()
                })
                browsing_history = {"collectionStatus": "error", "error": str(e)}
            
            # Collect downloads with error handling
            try:
                downloads_data = collect_downloads(profile_path)
                firefox_data["downloads"]["collectionMetadata"]["profilesProcessed"] += 1
            except Exception as e:
                logger.error(f"Error collecting downloads from profile {profile_name}: {e}")
                firefox_data["downloads"]["collectionErrors"].append({
                    "profile": profile_name,
                    "profilePath": profile_path,
                    "error": str(e),
                    "timestamp": TimeUtils.get_unix_timestamp()
                })
                downloads_data = {"collectionStatus": "error", "error": str(e)}
            
            # Collect add-ons with error handling
            try:
                addons_data = collect_addons(profile_path)
                firefox_data["addons"]["collectionMetadata"]["profilesProcessed"] += 1
            except Exception as e:
                logger.error(f"Error collecting add-ons from profile {profile_name}: {e}")
                firefox_data["addons"]["collectionErrors"].append({
                    "profile": profile_name,
                    "profilePath": profile_path,
                    "error": str(e),
                    "timestamp": TimeUtils.get_unix_timestamp()
                })
                addons_data = {"collectionStatus": "error", "error": str(e)}
            
            # Collect search history with error handling
            try:
                search_data = collect_search_history(profile_path)
                firefox_data["searchHistory"]["collectionMetadata"]["profilesProcessed"] += 1
            except Exception as e:
                logger.error(f"Error collecting search history from profile {profile_name}: {e}")
                firefox_data["searchHistory"]["collectionErrors"].append({
                    "profile": profile_name,
                    "profilePath": profile_path,
                    "error": str(e),
                    "timestamp": TimeUtils.get_unix_timestamp()
                })
                search_data = {"collectionStatus": "error", "error": str(e)}
            
            # Aggregate data into artifact-specific sections
            _aggregate_browsing_history(firefox_data["browsingHistory"], browsing_history, profile_name)
            _aggregate_downloads(firefox_data["downloads"], downloads_data, profile_name)
            _aggregate_addons(firefox_data["addons"], addons_data, profile_name)
            _aggregate_search_history(firefox_data["searchHistory"], search_data, profile_name)
        
        # Update final status for each artifact section
        for artifact_type in ["browsingHistory", "downloads", "addons", "searchHistory"]:
            if firefox_data[artifact_type]["collectionErrors"]:
                firefox_data[artifact_type]["collectionMetadata"]["status"] = "completed_with_errors"
            else:
                firefox_data[artifact_type]["collectionMetadata"]["status"] = "completed"
        
        logger.info(f"Successfully collected Firefox data from {len(profiles)} profiles")
        
    except Exception as e:
        error_msg = f"Error collecting Firefox artifacts: {str(e)}"
        logger.error(error_msg)
        # Add critical error to all artifact sections
        for artifact_type in ["browsingHistory", "downloads", "addons", "searchHistory"]:
            firefox_data[artifact_type]["collectionErrors"].append({
                "error": f"Critical collection error: {str(e)}",
                "timestamp": TimeUtils.get_unix_timestamp()
            })
            firefox_data[artifact_type]["collectionMetadata"]["status"] = "failed"
    
    return firefox_data


def _aggregate_browsing_history(history_section: Dict[str, Any], profile_history: Dict[str, Any], profile_name: str) -> None:
    """Aggregate browsing history data from a profile into the main history section."""
    if profile_history.get('collectionStatus') == 'success' and profile_history.get('entries'):
        # Add profile source info
        history_section['profileSources'].append({
            'profileName': profile_name,
            'entryCount': len(profile_history['entries']),
            'collectionStatus': profile_history['collectionStatus'],
            'collectionTimestamp': profile_history.get('collectionTimestamp')
        })
        
        # Add entries with profile source
        for entry in profile_history['entries']:
            entry_with_source = entry.copy()
            entry_with_source['sourceProfile'] = profile_name
            history_section['entries'].append(entry_with_source)
        
        history_section['totalEntries'] += len(profile_history['entries'])


def _aggregate_downloads(downloads_section: Dict[str, Any], profile_downloads: Dict[str, Any], profile_name: str) -> None:
    """Aggregate downloads data from a profile into the main downloads section."""
    if profile_downloads.get('collectionStatus') == 'success' and profile_downloads.get('entries'):
        # Add profile source info
        downloads_section['profileSources'].append({
            'profileName': profile_name,
            'downloadCount': len(profile_downloads['entries']),
            'collectionStatus': profile_downloads['collectionStatus'],
            'collectionTimestamp': profile_downloads.get('collectionTimestamp')
        })
        
        # Add entries with profile source
        for entry in profile_downloads['entries']:
            entry_with_source = entry.copy()
            entry_with_source['sourceProfile'] = profile_name
            downloads_section['entries'].append(entry_with_source)
        
        downloads_section['totalDownloads'] += len(profile_downloads['entries'])


def _aggregate_addons(addons_section: Dict[str, Any], profile_addons: Dict[str, Any], profile_name: str) -> None:
    """Aggregate addons data from a profile into the main addons section."""
    if profile_addons.get('collectionStatus') == 'success':
        total_addons = 0
        
        # Process extensions
        if profile_addons.get('extensions'):
            for extension in profile_addons['extensions']:
                ext_with_source = extension.copy()
                ext_with_source['sourceProfile'] = profile_name
                addons_section['extensions'].append(ext_with_source)
            total_addons += len(profile_addons['extensions'])
        
        # Process themes
        if profile_addons.get('themes'):
            for theme in profile_addons['themes']:
                theme_with_source = theme.copy()
                theme_with_source['sourceProfile'] = profile_name
                addons_section['themes'].append(theme_with_source)
            total_addons += len(profile_addons['themes'])
        
        # Process plugins
        if profile_addons.get('plugins'):
            for plugin in profile_addons['plugins']:
                plugin_with_source = plugin.copy()
                plugin_with_source['sourceProfile'] = profile_name
                addons_section['plugins'].append(plugin_with_source)
            total_addons += len(profile_addons['plugins'])
        
        # Add profile source info
        addons_section['profileSources'].append({
            'profileName': profile_name,
            'addonCount': total_addons,
            'extensionCount': len(profile_addons.get('extensions', [])),
            'themeCount': len(profile_addons.get('themes', [])),
            'pluginCount': len(profile_addons.get('plugins', [])),
            'collectionStatus': profile_addons['collectionStatus'],
            'collectionTimestamp': profile_addons.get('collectionTimestamp')
        })
        
        addons_section['totalAddons'] += total_addons


def _aggregate_search_history(search_section: Dict[str, Any], profile_search: Dict[str, Any], profile_name: str) -> None:
    """Aggregate search history data from a profile into the main search section."""
    if profile_search.get('collectionStatus') == 'success':
        total_entries = 0
        
        # Process search terms
        if profile_search.get('searchTerms'):
            for term in profile_search['searchTerms']:
                term_with_source = term.copy()
                term_with_source['sourceProfile'] = profile_name
                search_section['searchTerms'].append(term_with_source)
            total_entries += len(profile_search['searchTerms'])
        
        # Process form history
        if profile_search.get('formHistory'):
            for form in profile_search['formHistory']:
                form_with_source = form.copy()
                form_with_source['sourceProfile'] = profile_name
                search_section['formHistory'].append(form_with_source)
            total_entries += len(profile_search['formHistory'])
        
        # Add profile source info
        search_section['profileSources'].append({
            'profileName': profile_name,
            'searchTermCount': len(profile_search.get('searchTerms', [])),
            'formHistoryCount': len(profile_search.get('formHistory', [])),
            'totalEntries': total_entries,
            'collectionStatus': profile_search['collectionStatus'],
            'collectionTimestamp': profile_search.get('collectionTimestamp')
        })
        
        search_section['totalEntries'] += total_entries