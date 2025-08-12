"""Network connections data collection module.

This module handles collection of established network connections,
routing information, ARP table data, DNS cache entries, and detailed
network connection descriptors with process associations.
"""

import os
import time
import json
import socket
from infrastructure.general.system_utils import SystemUtils
from infrastructure.logging import get_logger


def collect_established_connections():
    """
    Collect comprehensive information about network connections and related data.
    
    Returns:
        dict: Detailed network connections data with metadata and structured information.
    """
    connections_data = {}
    system_utils = SystemUtils()
    logger = get_logger()
    
    try:
        # Collection metadata
        connections_data["collectionInfo"] = {
            "type": "network_connections",
            "timestamp": time.time(),
            "extractor": "SEA_Network"
        }
        
        # Get established connections with netstat
        netstat_output = system_utils.run_command(["netstat", "-tuan"])
        connections_data["netstatRaw"] = netstat_output
        
        # Parse netstat output into structured format
        if netstat_output.get('success') and netstat_output.get('output'):
            connections_data["networkConnections"] = _parse_netstat_output(netstat_output['output'])
        
        # Get detailed connection information with process associations
        ss_output = system_utils.run_command(["ss", "-tuanp"])  # Include process info
        if ss_output.get('success'):
            connections_data["detailedConnections"] = _parse_ss_output(ss_output.get('output', ''))
        
        # Get connection tracking information if available
        conntrack_output = system_utils.run_command(["conntrack", "-L"])
        if conntrack_output.get('success'):
            connections_data["connectionTracking"] = conntrack_output
        
        # Get routing table with detailed information
        route_output = system_utils.run_command(["route", "-n"])
        connections_data["routingTableRaw"] = route_output
        
        # Parse routing table into structured format
        if route_output.get('success') and route_output.get('output'):
            connections_data["routingTable"] = _parse_routing_table(route_output['output'])
        
        # Get ARP table
        arp_output = system_utils.run_command(["arp", "-an"])
        connections_data["arpTableRaw"] = arp_output
        
        # Parse ARP table into structured format
        if arp_output.get('success') and arp_output.get('output'):
            connections_data["arpCache"] = _parse_arp_table(arp_output['output'])
        
        # Collect DNS cache information
        connections_data["dnsCache"] = _collect_dns_cache_info(system_utils)
        
        # Get network interface information
        connections_data["networkInterfaces"] = _collect_network_interfaces(system_utils)
        
        # Get network statistics
        connections_data["networkStats"] = _collect_network_statistics(system_utils)
        
        # Get firewall rules if available
        connections_data["firewallRules"] = _collect_firewall_rules(system_utils)
        
        logger.info("Network connections data collection completed successfully")
        
    except Exception as e:
        error_msg = f"Error collecting network connections data: {str(e)}"
        logger.error(error_msg)
        connections_data["error"] = {
            "message": error_msg,
            "timestamp": time.time(),
            "type": "collection_error"
        }
    
    return connections_data


def _parse_netstat_output(netstat_output):
    """
    Parse netstat command output into structured format.
    
    Args:
        netstat_output (str): Raw netstat command output
        
    Returns:
        list: Structured network connection information
    """
    connections = []
    lines = netstat_output.strip().split('\n')
    
    for line in lines:
        if line.strip() and not line.startswith('Active') and not line.startswith('Proto'):
            parts = line.split()
            if len(parts) >= 6:
                connection_info = {
                    "protocol": parts[0],
                    "localAddress": parts[3],
                    "remoteAddress": parts[4] if len(parts) > 4 else "",
                    "state": parts[5] if len(parts) > 5 else "",
                    "timestamp": time.time(),
                    "extractor": "SEA_Network"
                }
                
                # Parse local and remote addresses
                if ':' in connection_info["localAddress"]:
                    addr_parts = connection_info["localAddress"].rsplit(':', 1)
                    connection_info["localIP"] = addr_parts[0]
                    connection_info["localPort"] = addr_parts[1]
                
                if ':' in connection_info["remoteAddress"]:
                    addr_parts = connection_info["remoteAddress"].rsplit(':', 1)
                    connection_info["remoteIP"] = addr_parts[0]
                    connection_info["remotePort"] = addr_parts[1]
                
                connections.append(connection_info)
    
    return connections


def _parse_ss_output(ss_output):
    """
    Parse ss command output into structured format.
    
    Args:
        ss_output (str): Raw ss command output
        
    Returns:
        list: Structured detailed connection information
    """
    connections = []
    lines = ss_output.strip().split('\n')
    
    for line in lines:
        if line.strip() and not line.startswith('Netid') and not line.startswith('State'):
            parts = line.split()
            if len(parts) >= 5:
                connection_info = {
                    "netid": parts[0],
                    "state": parts[1],
                    "recvQ": parts[2],
                    "sendQ": parts[3],
                    "localAddress": parts[4],
                    "peerAddress": parts[5] if len(parts) > 5 else "",
                    "process": parts[6] if len(parts) > 6 else "",
                    "timestamp": time.time(),
                    "extractor": "SEA_Network"
                }
                
                # Parse process information if available
                if connection_info["process"] and 'pid=' in connection_info["process"]:
                    process_parts = connection_info["process"].split(',')
                    for part in process_parts:
                        if 'pid=' in part:
                            connection_info["pid"] = part.split('=')[1]
                        elif part and not part.startswith('users:'):
                            connection_info["processName"] = part.strip('"')
                
                connections.append(connection_info)
    
    return connections


def _parse_routing_table(route_output):
    """
    Parse routing table output into structured format.
    
    Args:
        route_output (str): Raw route command output
        
    Returns:
        list: Structured routing table entries
    """
    routes = []
    lines = route_output.strip().split('\n')
    
    # Skip header lines
    for line in lines[2:]:  # Usually first 2 lines are headers
        if line.strip():
            parts = line.split()
            if len(parts) >= 8:
                route_entry = {
                    "destination": parts[0],
                    "gateway": parts[1],
                    "genmask": parts[2],
                    "flags": parts[3],
                    "metric": parts[4],
                    "ref": parts[5],
                    "use": parts[6],
                    "interface": parts[7],
                    "timestamp": time.time(),
                    "extractor": "SEA_Network"
                }
                routes.append(route_entry)
    
    return routes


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
                    "interface": parts[-1] if len(parts) > 5 else "",
                    "timestamp": time.time(),
                    "extractor": "SEA_Network"
                }
                arp_entries.append(arp_entry)
    
    return arp_entries


def _collect_dns_cache_info(system_utils):
    """
    Collect DNS cache information.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: DNS cache information
    """
    dns_info = {}
    
    try:
        # Get DNS configuration
        resolv_conf = system_utils.run_command(["cat", "/etc/resolv.conf"])
        if resolv_conf.get('success'):
            dns_info["resolvConf"] = resolv_conf
        
        # Get hosts file
        hosts_file = system_utils.run_command(["cat", "/etc/hosts"])
        if hosts_file.get('success'):
            dns_info["hostsFile"] = hosts_file
        
        # Try to get systemd-resolved cache if available
        resolved_cache = system_utils.run_command(["systemd-resolve", "--statistics"])
        if resolved_cache.get('success'):
            dns_info["systemdResolved"] = resolved_cache
        
        dns_info["timestamp"] = time.time()
        
    except Exception as e:
        dns_info["error"] = str(e)
    
    return dns_info


def _collect_network_interfaces(system_utils):
    """
    Collect network interface information.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: Network interface information
    """
    interface_info = {}
    
    try:
        # Get interface configuration
        ifconfig_output = system_utils.run_command(["ifconfig", "-a"])
        if ifconfig_output.get('success'):
            interface_info["ifconfig"] = ifconfig_output
        
        # Get interface statistics
        ip_output = system_utils.run_command(["ip", "addr", "show"])
        if ip_output.get('success'):
            interface_info["ipAddr"] = ip_output
        
        # Get interface link information
        ip_link = system_utils.run_command(["ip", "link", "show"])
        if ip_link.get('success'):
            interface_info["ipLink"] = ip_link
        
        interface_info["timestamp"] = time.time()
        
    except Exception as e:
        interface_info["error"] = str(e)
    
    return interface_info


def _collect_network_statistics(system_utils):
    """
    Collect network statistics.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: Network statistics
    """
    stats = {}
    
    try:
        # Get network statistics from /proc
        net_dev = system_utils.run_command(["cat", "/proc/net/dev"])
        if net_dev.get('success'):
            stats["networkDevices"] = net_dev
        
        # Get TCP statistics
        tcp_stats = system_utils.run_command(["cat", "/proc/net/tcp"])
        if tcp_stats.get('success'):
            stats["tcpConnections"] = tcp_stats
        
        # Get UDP statistics
        udp_stats = system_utils.run_command(["cat", "/proc/net/udp"])
        if udp_stats.get('success'):
            stats["udpConnections"] = udp_stats
        
        stats["timestamp"] = time.time()
        
    except Exception as e:
        stats["error"] = str(e)
    
    return stats


def _collect_firewall_rules(system_utils):
    """
    Collect firewall rules information.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: Firewall rules information
    """
    firewall_info = {}
    
    try:
        # Get iptables rules
        iptables_output = system_utils.run_command(["iptables", "-L", "-n", "-v"])
        if iptables_output.get('success'):
            firewall_info["iptables"] = iptables_output
        
        # Get ip6tables rules
        ip6tables_output = system_utils.run_command(["ip6tables", "-L", "-n", "-v"])
        if ip6tables_output.get('success'):
            firewall_info["ip6tables"] = ip6tables_output
        
        # Get ufw status if available
        ufw_output = system_utils.run_command(["ufw", "status", "verbose"])
        if ufw_output.get('success'):
            firewall_info["ufw"] = ufw_output
        
        firewall_info["timestamp"] = time.time()
        
    except Exception as e:
        firewall_info["error"] = str(e)
    
    return firewall_info