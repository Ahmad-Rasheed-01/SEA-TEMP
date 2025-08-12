"""UFW (Uncomplicated Firewall) log parser for structured log analysis.

This module parses /var/log/ufw.log entries into structured format
for firewall activity and network security analysis.
"""

import re
import os
from datetime import datetime
from infrastructure.logging import get_logger
from .log_utils import read_all_log_files, get_log_file_info


def parse_ufw_log(log_path):
    """
    Parse UFW log entries into structured format.
    
    Args:
        log_path (str): Path to the ufw.log file
        
    Returns:
        dict: Structured UFW log data
    """
    logger = get_logger()
    
    result = {
        "status": "success",
        "log_type": "ufw",
        "source_path": log_path,
        "entries": [],
        "statistics": {
            "total_entries": 0,
            "blocked_connections": 0,
            "allowed_connections": 0,
            "denied_connections": 0,
            "source_ips": {},
            "destination_ips": {},
            "ports": {},
            "protocols": {},
            "interfaces": {},
            "countries": {},
            "attack_patterns": {
                "port_scans": 0,
                "brute_force_attempts": 0,
                "ddos_indicators": 0,
                "suspicious_sources": [],
                "blocked_services": {},
                "top_attackers": {}
            },
            "time_analysis": {
                "hourly_distribution": {},
                "daily_patterns": {},
                "peak_activity_times": []
            },
            "network_security": {
                "inbound_blocks": 0,
                "outbound_blocks": 0,
                "tcp_blocks": 0,
                "udp_blocks": 0,
                "icmp_blocks": 0,
                "high_risk_ports": {},
                "geographic_threats": {}
            }
        }
    }
    
    # UFW log pattern: timestamp hostname kernel: [UFW BLOCK/ALLOW] IN=... OUT=... SRC=... DST=... ...
    ufw_pattern = re.compile(r'^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+[+-]\d{2}:\d{2})\s+(\S+)\s+kernel:\s*\[UFW\s+(\w+)\]\s*(.*)$')
    
    try:
        # Get information about all available log files
        log_file_info = get_log_file_info(log_path)
        result["log_files_info"] = log_file_info
        
        if log_file_info["total_files"] == 0:
            result["status"] = "file_not_found"
            return result
        
        # Process all log files (current and rotated)
        global_line_num = 0
        for file_path, line, file_line_num in read_all_log_files(log_path):
            if not line:
                continue
            
            global_line_num += 1
                    
            match = ufw_pattern.match(line)
            if match:
                timestamp_str, hostname, action, details = match.groups()
                
                # Convert timestamp to Unix format
                try:
                    dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                    unix_timestamp = int(dt.timestamp())
                except:
                    unix_timestamp = None
                
                # Parse UFW details
                parsed_details = _parse_ufw_details(details)
                
                # Analyze the UFW entry
                analysis = _analyze_ufw_entry(action, parsed_details)
                
                entry = {
                    "source_file": file_path,
                    "timestamp": unix_timestamp,
                    "hostname": hostname,
                    "action": action.lower(),
                    "details": parsed_details,
                    "source_ip": parsed_details.get("SRC"),
                    "destination_ip": parsed_details.get("DST"),
                    "source_port": parsed_details.get("SPT"),
                    "destination_port": parsed_details.get("DPT"),
                    "protocol": parsed_details.get("PROTO"),
                    "interface_in": parsed_details.get("IN"),
                    "interface_out": parsed_details.get("OUT"),
                    "packet_length": parsed_details.get("LEN"),
                    "ttl": parsed_details.get("TTL"),
                    "flags": parsed_details.get("FLAGS"),
                    "threat_level": analysis["threat_level"],
                    "attack_type": analysis["attack_type"],
                    "service_targeted": analysis["service_targeted"],
                    "geographic_info": analysis["geographic_info"],
                    "security_assessment": analysis["security_assessment"]
                    }
                
                result["entries"].append(entry)
                
                # Update statistics
                result["statistics"]["total_entries"] += 1
                
                # Track time analysis
                try:
                    dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                    
                    hour = dt.hour
                    if hour in result["statistics"]["time_analysis"]["hourly_distribution"]:
                        result["statistics"]["time_analysis"]["hourly_distribution"][hour] += 1
                    else:
                        result["statistics"]["time_analysis"]["hourly_distribution"][hour] = 1
                        
                except ValueError:
                    pass
                
                # Update category-specific statistics
                _update_ufw_statistics(result, entry, analysis)
            else:
                # Handle malformed lines or non-UFW kernel messages
                entry = {
                    "source_file": file_path,
                    "file_line_number": file_line_num,
                    "timestamp": None,
                    "hostname": None,
                    "action": "unknown",
                    "details": {},
                    "source_ip": None,
                    "destination_ip": None,
                    "source_port": None,
                    "destination_port": None,
                    "protocol": None,
                    "interface_in": None,
                    "interface_out": None,
                    "packet_length": None,
                    "ttl": None,
                    "flags": None,
                    "threat_level": "unknown",
                    "attack_type": "unknown",
                    "service_targeted": None,
                    "geographic_info": None,
                    "security_assessment": "unknown",
                    "parse_error": "malformed_line"
                }
                result["entries"].append(entry)
                result["statistics"]["total_entries"] += 1
                    
    except Exception as e:
        logger.error(f"Error parsing UFW log: {str(e)}")
        result["status"] = "error"
        result["error"] = str(e)
    
    return result


def _parse_ufw_details(details):
    """
    Parse UFW log details into key-value pairs.
    
    Args:
        details (str): UFW log details string
        
    Returns:
        dict: Parsed details
    """
    parsed = {}
    
    # Pattern for key=value pairs
    kv_pattern = re.compile(r'(\w+)=([^\s]+)')
    
    for match in kv_pattern.finditer(details):
        key, value = match.groups()
        parsed[key] = value
    
    return parsed


def _analyze_ufw_entry(action, details):
    """
    Analyze UFW entry for threat assessment and categorization.
    
    Args:
        action (str): UFW action (BLOCK, ALLOW, DENY)
        details (dict): Parsed UFW details
        
    Returns:
        dict: Analysis results
    """
    analysis = {
        "threat_level": "low",
        "attack_type": "unknown",
        "service_targeted": None,
        "geographic_info": None,
        "security_assessment": "normal"
    }
    
    src_ip = details.get("SRC")
    dst_port = details.get("DPT")
    protocol = details.get("PROTO", "").lower()
    
    # Determine threat level
    if action.upper() in ["BLOCK", "DENY"]:
        analysis["threat_level"] = "medium"
        analysis["security_assessment"] = "blocked_threat"
    
    # Analyze destination port for service identification
    if dst_port:
        port_num = int(dst_port) if dst_port.isdigit() else 0
        analysis["service_targeted"] = _identify_service_by_port(port_num)
        
        # High-risk ports indicate higher threat level
        high_risk_ports = [22, 23, 21, 25, 53, 80, 443, 993, 995, 3389, 5432, 3306]
        if port_num in high_risk_ports:
            analysis["threat_level"] = "high"
    
    # Analyze attack patterns
    if dst_port:
        port_num = int(dst_port) if dst_port.isdigit() else 0
        
        # Common attack ports
        if port_num in [22, 23, 21]:  # SSH, Telnet, FTP
            analysis["attack_type"] = "brute_force_attempt"
            analysis["threat_level"] = "high"
        elif port_num in [80, 443, 8080, 8443]:  # Web services
            analysis["attack_type"] = "web_attack"
        elif port_num in [135, 139, 445]:  # Windows services
            analysis["attack_type"] = "windows_exploit_attempt"
            analysis["threat_level"] = "high"
        elif port_num in [1433, 3306, 5432]:  # Database ports
            analysis["attack_type"] = "database_attack"
            analysis["threat_level"] = "high"
        elif port_num < 1024:  # Privileged ports
            analysis["attack_type"] = "service_probe"
        else:
            analysis["attack_type"] = "port_scan"
    
    # Analyze source IP patterns
    if src_ip:
        # Check for private IP ranges
        if _is_private_ip(src_ip):
            analysis["geographic_info"] = "internal_network"
            analysis["threat_level"] = "low"  # Internal traffic is generally less threatening
        else:
            analysis["geographic_info"] = "external_network"
            if analysis["threat_level"] == "low":
                analysis["threat_level"] = "medium"  # External blocked traffic is more concerning
    
    # Protocol-specific analysis
    if protocol == "tcp":
        flags = details.get("FLAGS", "")
        if "SYN" in flags and "ACK" not in flags:
            analysis["attack_type"] = "tcp_syn_scan"
        elif "FIN" in flags:
            analysis["attack_type"] = "tcp_fin_scan"
        elif "NULL" in flags:
            analysis["attack_type"] = "tcp_null_scan"
    elif protocol == "udp":
        analysis["attack_type"] = "udp_probe"
    elif protocol == "icmp":
        analysis["attack_type"] = "icmp_probe"
    
    return analysis


def _identify_service_by_port(port):
    """
    Identify service by port number.
    
    Args:
        port (int): Port number
        
    Returns:
        str: Service name or None
    """
    common_ports = {
        21: "FTP",
        22: "SSH",
        23: "Telnet",
        25: "SMTP",
        53: "DNS",
        80: "HTTP",
        110: "POP3",
        143: "IMAP",
        443: "HTTPS",
        993: "IMAPS",
        995: "POP3S",
        1433: "MSSQL",
        3306: "MySQL",
        3389: "RDP",
        5432: "PostgreSQL",
        8080: "HTTP-Alt",
        8443: "HTTPS-Alt"
    }
    
    return common_ports.get(port)


def _is_private_ip(ip):
    """
    Check if IP address is in private range.
    
    Args:
        ip (str): IP address
        
    Returns:
        bool: True if private IP
    """
    try:
        parts = [int(x) for x in ip.split('.')]
        
        # 10.0.0.0/8
        if parts[0] == 10:
            return True
        # 172.16.0.0/12
        elif parts[0] == 172 and 16 <= parts[1] <= 31:
            return True
        # 192.168.0.0/16
        elif parts[0] == 192 and parts[1] == 168:
            return True
        # 127.0.0.0/8 (localhost)
        elif parts[0] == 127:
            return True
            
    except (ValueError, IndexError):
        pass
    
    return False


def _update_ufw_statistics(result, entry, analysis):
    """
    Update UFW-specific statistics based on parsed entry.
    
    Args:
        result (dict): Result dictionary to update
        entry (dict): Parsed entry
        analysis (dict): Analysis results
    """
    stats = result["statistics"]
    
    # Update action counts
    action = entry["action"]
    if action == "block":
        stats["blocked_connections"] += 1
        stats["network_security"]["inbound_blocks"] += 1
    elif action == "allow":
        stats["allowed_connections"] += 1
    elif action == "deny":
        stats["denied_connections"] += 1
    
    # Track source IPs
    src_ip = entry["source_ip"]
    if src_ip:
        if src_ip in stats["source_ips"]:
            stats["source_ips"][src_ip] += 1
        else:
            stats["source_ips"][src_ip] = 1
        
        # Track top attackers for blocked connections
        if action in ["block", "deny"]:
            if src_ip in stats["attack_patterns"]["top_attackers"]:
                stats["attack_patterns"]["top_attackers"][src_ip] += 1
            else:
                stats["attack_patterns"]["top_attackers"][src_ip] = 1
    
    # Track destination IPs
    dst_ip = entry["destination_ip"]
    if dst_ip:
        if dst_ip in stats["destination_ips"]:
            stats["destination_ips"][dst_ip] += 1
        else:
            stats["destination_ips"][dst_ip] = 1
    
    # Track ports
    dst_port = entry["destination_port"]
    if dst_port:
        if dst_port in stats["ports"]:
            stats["ports"][dst_port] += 1
        else:
            stats["ports"][dst_port] = 1
        
        # Track high-risk ports
        if action in ["block", "deny"]:
            if dst_port in stats["network_security"]["high_risk_ports"]:
                stats["network_security"]["high_risk_ports"][dst_port] += 1
            else:
                stats["network_security"]["high_risk_ports"][dst_port] = 1
    
    # Track protocols
    protocol = entry["protocol"]
    if protocol:
        if protocol in stats["protocols"]:
            stats["protocols"][protocol] += 1
        else:
            stats["protocols"][protocol] = 1
        
        # Track protocol-specific blocks
        if action in ["block", "deny"]:
            if protocol.lower() == "tcp":
                stats["network_security"]["tcp_blocks"] += 1
            elif protocol.lower() == "udp":
                stats["network_security"]["udp_blocks"] += 1
            elif protocol.lower() == "icmp":
                stats["network_security"]["icmp_blocks"] += 1
    
    # Track interfaces
    interface_in = entry["interface_in"]
    if interface_in:
        if interface_in in stats["interfaces"]:
            stats["interfaces"][interface_in] += 1
        else:
            stats["interfaces"][interface_in] = 1
    
    # Track attack patterns
    attack_type = analysis["attack_type"]
    if attack_type != "unknown" and action in ["block", "deny"]:
        if attack_type == "port_scan" or "scan" in attack_type:
            stats["attack_patterns"]["port_scans"] += 1
        elif "brute_force" in attack_type:
            stats["attack_patterns"]["brute_force_attempts"] += 1
    
    # Track blocked services
    service = analysis["service_targeted"]
    if service and action in ["block", "deny"]:
        if service in stats["attack_patterns"]["blocked_services"]:
            stats["attack_patterns"]["blocked_services"][service] += 1
        else:
            stats["attack_patterns"]["blocked_services"][service] = 1
    
    # Track geographic threats
    geo_info = analysis["geographic_info"]
    if geo_info and action in ["block", "deny"]:
        if geo_info in stats["network_security"]["geographic_threats"]:
            stats["network_security"]["geographic_threats"][geo_info] += 1
        else:
            stats["network_security"]["geographic_threats"][geo_info] = 1
    
    # Track suspicious sources (high threat level)
    if (analysis["threat_level"] == "high" and 
        src_ip and 
        src_ip not in stats["attack_patterns"]["suspicious_sources"]):
        stats["attack_patterns"]["suspicious_sources"].append(src_ip)