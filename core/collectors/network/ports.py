"""Network ports data collection module.

This module handles collection of open network ports information
using various tools like netstat, ss, and lsof.
"""

import time
from infrastructure.general.system_utils import SystemUtils


def collect_network_ports():
    """
    Collect information about open network ports.
    
    Returns:
        dict: Network ports data.
    """
    ports_data = {}
    system_utils = SystemUtils()
    
    try:
        # Get open ports with lsof
        lsof_result = system_utils.run_command(["lsof", "-i", "-P", "-n"])
        if lsof_result.get('success'):
            ports_data["openPorts"] = {
                "ports": _parse_lsof_output(lsof_result.get('stdout', '')),
                "commands_used": ["lsof -i -P -n"],
                "timestamp": time.time(),
                "extractor": "SEA_Network"
            }
        else:
            ports_data["openPorts"] = {
                "ports": [],
                "commands_used": ["lsof -i -P -n"],
                "timestamp": time.time(),
                "extractor": "SEA_Network",
                "error": "Command failed or not available"
            }
        
        # Get network connections with netstat
        netstat_output = system_utils.run_command(["netstat", "-tuan"])
        if netstat_output.get('success'):
            ports_data["networkConnections"] = {
                "connections": _parse_netstat_output(netstat_output.get('stdout', '')),
                "commands_used": ["netstat -tuan"],
                "timestamp": time.time(),
                "extractor": "SEA_Network"
            }
        else:
            ports_data["networkConnections"] = {
                "connections": [],
                "commands_used": ["netstat -tuan"],
                "timestamp": time.time(),
                "extractor": "SEA_Network",
                "error": "Command failed or not available"
            }
        
        # Get socket statistics with ss command
        ss_output = system_utils.run_command(["ss", "-tuanp"])
        if ss_output.get('success'):
            ports_data["socketStatistics"] = {
                "sockets": _parse_ss_output(ss_output.get('stdout', '')),
                "commands_used": ["ss -tuanp"],
                "timestamp": time.time(),
                "extractor": "SEA_Network"
            }
        else:
            ports_data["socketStatistics"] = {
                "sockets": [],
                "commands_used": ["ss -tuanp"],
                "timestamp": time.time(),
                "extractor": "SEA_Network",
                "error": "Command failed or not available"
            }
        
    except Exception as e:
        ports_data["error"] = str(e)
    
    return ports_data


def _parse_lsof_output(lsof_output):
    """
    Parse lsof command output into structured format.
    
    Args:
        lsof_output (str): Raw lsof command output
        
    Returns:
        list: Structured open ports information
    """
    ports = []
    lines = lsof_output.strip().split('\n')
    
    for line in lines:
        if line.strip() and not line.startswith('COMMAND'):
            parts = line.split()
            if len(parts) >= 9:
                port_info = {
                    "command": parts[0],
                    "pid": parts[1],
                    "user": parts[2],
                    "fd": parts[3],
                    "type": parts[4],
                    "device": parts[5],
                    "size_off": parts[6],
                    "node": parts[7],
                    "name": parts[8] if len(parts) > 8 else "",
                    "timestamp": time.time(),
                    "extractor": "SEA_Network"
                }
                
                # Parse network address if available
                if len(parts) > 8 and ':' in parts[8]:
                    addr_parts = parts[8].split(':')
                    if len(addr_parts) >= 2:
                        port_info["address"] = addr_parts[0]
                        port_info["port"] = addr_parts[-1]
                
                ports.append(port_info)
    
    return ports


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


def _parse_lsof_output(lsof_output):
    """
    Parse lsof command output into structured format.
    
    Args:
        lsof_output (str): Raw lsof command output
        
    Returns:
        list: Structured open ports information
    """
    ports = []
    lines = lsof_output.strip().split('\n')
    
    for line in lines:
        if line.strip() and not line.startswith('COMMAND'):
            parts = line.split()
            if len(parts) >= 9:
                port_info = {
                    "command": parts[0],
                    "pid": parts[1],
                    "user": parts[2],
                    "fd": parts[3],
                    "type": parts[4],
                    "device": parts[5],
                    "sizeOff": parts[6],
                    "node": parts[7],
                    "name": ' '.join(parts[8:]),
                    "timestamp": time.time(),
                    "extractor": "SEA_Network"
                }
                
                # Parse network information from name field
                if '->' in port_info["name"]:
                    # Connection format: local->remote
                    local_remote = port_info["name"].split('->')
                    port_info["localAddress"] = local_remote[0].strip()
                    port_info["remoteAddress"] = local_remote[1].strip()
                elif '(' in port_info["name"]:
                    # Listening format: address (LISTEN)
                    addr_state = port_info["name"].split('(')
                    port_info["localAddress"] = addr_state[0].strip()
                    port_info["state"] = addr_state[1].strip(')')
                else:
                    port_info["localAddress"] = port_info["name"]
                
                # Extract IP and port from addresses
                if "localAddress" in port_info and ':' in port_info["localAddress"]:
                    addr_parts = port_info["localAddress"].rsplit(':', 1)
                    port_info["localIP"] = addr_parts[0]
                    port_info["localPort"] = addr_parts[1]
                
                if "remoteAddress" in port_info and ':' in port_info["remoteAddress"]:
                    addr_parts = port_info["remoteAddress"].rsplit(':', 1)
                    port_info["remoteIP"] = addr_parts[0]
                    port_info["remotePort"] = addr_parts[1]
                
                ports.append(port_info)
    
    return ports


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