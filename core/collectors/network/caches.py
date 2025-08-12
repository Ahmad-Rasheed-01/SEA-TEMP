"""Network caches data collection module.

This module handles collection of network cache information including
ARP cache and DNS cache data.
"""

import time
from infrastructure.general.system_utils import SystemUtils
from infrastructure.logging import get_logger


def collect_network_caches():
    """
    Collect information about network caches.
    
    Returns:
        dict: Network cache data including ARP and DNS cache information.
    """
    cache_data = {}
    system_utils = SystemUtils()
    logger = get_logger()
    
    try:
        # Collection metadata
        cache_data["collectionInfo"] = {
            "type": "network_caches",
            "timestamp": time.time(),
            "extractor": "SEA_Network"
        }
        
        # Get ARP table
        arp_output = system_utils.run_command(["arp", "-an"])
        if arp_output.get('success'):
            cache_data["arpCache"] = {
                "entries": _parse_arp_table(arp_output.get('stdout', '')),
                "commands_used": ["arp -an"],
                "timestamp": time.time(),
                "extractor": "SEA_Network"
            }
        else:
            cache_data["arpCache"] = {
                "entries": [],
                "commands_used": ["arp -an"],
                "timestamp": time.time(),
                "extractor": "SEA_Network",
                "error": "Command failed or not available"
            }
        
        # Collect DNS cache information
        cache_data["dnsCache"] = _collect_dns_cache_info(system_utils)
        
        logger.info("Network caches data collection completed successfully")
        
    except Exception as e:
        error_msg = f"Error collecting network caches data: {str(e)}"
        logger.error(error_msg)
        cache_data["error"] = {
            "message": error_msg,
            "timestamp": time.time(),
            "type": "collection_error"
        }
    
    return cache_data


def _parse_arp_table(arp_output):
    """
    Parse ARP table output into structured format.
    
    Args:
        arp_output (str): Raw arp command output
        
    Returns:
        list: Structured ARP cache entries
    """
    arp_entries = []
    lines = arp_output.strip().split('\n')
    
    for line in lines:
        if line.strip() and '(' in line and ')' in line:
            # Parse format: hostname (ip) at mac [ether] on interface
            parts = line.split()
            if len(parts) >= 4:
                # Extract IP from parentheses
                ip_match = line[line.find('(')+1:line.find(')')]
                
                arp_entry = {
                    "hostname": parts[0] if not parts[0].startswith('(') else "",
                    "ipAddress": ip_match,
                    "macAddress": parts[3] if len(parts) > 3 else "",
                    "interface": parts[-1] if len(parts) > 5 else ""
                }
                arp_entries.append(arp_entry)
    
    return arp_entries


def _collect_dns_cache_info(system_utils):
    """
    Collect DNS cache information.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: DNS cache information with parsed data
    """
    dns_info = {
        "timestamp": time.time(),
        "extractor": "SEA_Network"
    }
    
    try:
        # Get DNS configuration from /etc/resolv.conf
        resolv_conf = system_utils.run_command(["cat", "/etc/resolv.conf"])
        if resolv_conf.get('success'):
            entries = []
            
            for line in resolv_conf.get('stdout', '').split('\n'):
                line = line.strip()
                if line and not line.startswith('#'):
                    if line.startswith('nameserver '):
                        parts = line.split()
                        if len(parts) >= 2:
                            entries.append({
                                 "type": "nameserver",
                                 "value": parts[1]
                             })
                    elif line.startswith('search '):
                        parts = line.split()
                        if len(parts) >= 2:
                            for domain in parts[1:]:
                                entries.append({
                                     "type": "search_domain",
                                     "value": domain
                                 })
                    elif line.startswith('options '):
                        parts = line.split()
                        if len(parts) >= 2:
                            for option in parts[1:]:
                                entries.append({
                                     "type": "option",
                                     "value": option
                                 })
            
            dns_info["resolv_conf"] = {
                "entries": entries,
                "commands_used": ["cat /etc/resolv.conf"],
                "timestamp": time.time(),
                "extractor": "SEA_Network"
            }
        
        # Get hosts file and parse entries
        hosts_file = system_utils.run_command(["cat", "/etc/hosts"])
        if hosts_file.get('success'):
            entries = []
            for line in hosts_file.get('stdout', '').split('\n'):
                line = line.strip()
                if line and not line.startswith('#'):
                    parts = line.split()
                    if len(parts) >= 2:
                        ip = parts[0]
                        hostnames = parts[1:]
                        # Create separate entry for each hostname
                        for hostname in hostnames:
                            entries.append({
                                "ip": ip,
                                "hostname": hostname
                            })
            
            dns_info["hosts_file"] = {
                "entries": entries,
                "commands_used": ["cat /etc/hosts"],
                "timestamp": time.time(),
                "extractor": "SEA_Network"
            }
        
        # DNS cache collection completed
        
    except Exception as e:
        dns_info["error"] = str(e)
    
    return dns_info