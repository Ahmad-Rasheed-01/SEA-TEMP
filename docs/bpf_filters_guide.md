# BPF Filters Guide for SEA Network Capture Utility

## Overview

The System Evidence Aggregator (SEA) Network Capture Utility supports Berkeley Packet Filter (BPF) expressions for precise network traffic filtering. This document provides comprehensive guidance on using BPF filters in both Basic and Advanced capture modes.

## Table of Contents

1. [Basic Filter Configuration](#basic-filter-configuration)
2. [Advanced Filter Configuration](#advanced-filter-configuration)
3. [BPF Filter Syntax](#bpf-filter-syntax)
4. [Common Filter Examples](#common-filter-examples)
5. [Protocol-Specific Filters](#protocol-specific-filters)
6. [Host and Network Filters](#host-and-network-filters)
7. [Port-Based Filters](#port-based-filters)
8. [Advanced Filter Combinations](#advanced-filter-combinations)
9. [Performance Considerations](#performance-considerations)
10. [Troubleshooting](#troubleshooting)

## Basic Filter Configuration

The Basic tab provides a simple interface for common filtering scenarios:

### Filter Input Field
- **Location**: Basic tab → Capture Filter section
- **Placeholder**: "Enter BPF filter expression (e.g., 'port 80' or 'host 192.168.1.1')"
- **Real-time Preview**: Changes are reflected immediately in the command preview

### Quick Reference Examples
The interface provides helpful examples:
- `port 80` - HTTP traffic
- `port 443` - HTTPS traffic
- `icmp` - ICMP/ping traffic
- `host 192.168.1.1` - Traffic to/from specific host

## Advanced Filter Configuration

The Advanced tab offers additional BPF filtering capabilities along with capture parameters:

### BPF Filter Field
- **Location**: Advanced tab → BPF Filter field
- **Placeholder**: "Advanced BPF filter expression"
- **Purpose**: More complex filtering expressions

### Additional Capture Parameters
- **Snapshot Length**: 68-65535 bytes (default: 65535)
- **Buffer Size**: 1-100 MB (default: 10 MB)
- **Promiscuous Mode**: Enabled by default
- **Timestamp Precision**: Microsecond or Nanosecond

## BPF Filter Syntax

### Basic Syntax Rules

1. **Case Sensitivity**: BPF expressions are case-insensitive for keywords
2. **Operators**: `and`, `or`, `not`, `&&`, `||`, `!`
3. **Parentheses**: Use for grouping expressions
4. **Comparison**: `=`, `!=`, `<`, `>`, `<=`, `>=`

### Filter Types

#### Host Filters
```
host <address>          # Traffic to/from specific host
src host <address>      # Traffic from specific source
dst host <address>      # Traffic to specific destination
```

#### Network Filters
```
net <network>           # Traffic to/from network
src net <network>       # Traffic from source network
dst net <network>       # Traffic to destination network
```

#### Port Filters
```
port <number>           # Traffic on specific port
src port <number>       # Traffic from source port
dst port <number>       # Traffic to destination port
portrange <start-end>   # Traffic in port range
```

#### Protocol Filters
```
tcp                     # TCP traffic only
udp                     # UDP traffic only
icmp                    # ICMP traffic only
arp                     # ARP traffic only
ip                      # IP traffic only
ip6                     # IPv6 traffic only
```

## Common Filter Examples

### Web Traffic
```bash
# HTTP traffic
port 80

# HTTPS traffic
port 443

# All web traffic
port 80 or port 443

# Web traffic to specific server
host 192.168.1.100 and (port 80 or port 443)
```

### Email Traffic
```bash
# SMTP
port 25

# POP3
port 110

# IMAP
port 143

# All email protocols
port 25 or port 110 or port 143 or port 993 or port 995
```

### DNS Traffic
```bash
# DNS queries
port 53

# DNS over TCP
tcp and port 53

# DNS over UDP
udp and port 53
```

### SSH and Remote Access
```bash
# SSH traffic
port 22

# RDP traffic
port 3389

# VNC traffic
port 5900
```

## Protocol-Specific Filters

### TCP Flags
```bash
# SYN packets
tcp[tcpflags] & tcp-syn != 0

# FIN packets
tcp[tcpflags] & tcp-fin != 0

# RST packets
tcp[tcpflags] & tcp-rst != 0

# TCP connections (SYN or SYN-ACK)
tcp[tcpflags] & (tcp-syn|tcp-ack) != 0
```

### ICMP Types
```bash
# Ping requests
icmp[icmptype] = icmp-echo

# Ping replies
icmp[icmptype] = icmp-echoreply

# ICMP unreachable
icmp[icmptype] = icmp-unreach
```

### HTTP Specific
```bash
# HTTP GET requests
tcp and port 80 and tcp[((tcp[12:1] & 0xf0) >> 2):4] = 0x47455420

# HTTP POST requests
tcp and port 80 and tcp[((tcp[12:1] & 0xf0) >> 2):4] = 0x504f5354
```

## Host and Network Filters

### Single Host
```bash
# All traffic to/from host
host 192.168.1.100

# Traffic from specific host
src host 192.168.1.100

# Traffic to specific host
dst host 192.168.1.100
```

### Multiple Hosts
```bash
# Traffic between two hosts
host 192.168.1.100 and host 192.168.1.200

# Traffic to/from multiple hosts
host 192.168.1.100 or host 192.168.1.200
```

### Network Ranges
```bash
# Entire subnet
net 192.168.1.0/24

# Multiple subnets
net 192.168.1.0/24 or net 10.0.0.0/8

# Exclude local traffic
not net 192.168.1.0/24
```

### Broadcast and Multicast
```bash
# Broadcast traffic
broadcast

# Multicast traffic
multicast

# Exclude broadcast/multicast
not broadcast and not multicast
```

## Port-Based Filters

### Single Ports
```bash
# Specific port
port 8080

# Source port
src port 1234

# Destination port
dst port 5678
```

### Port Ranges
```bash
# Port range
portrange 8000-8999

# High ports (ephemeral)
port > 1024

# Well-known ports
port < 1024
```

### Multiple Ports
```bash
# Multiple specific ports
port 80 or port 443 or port 8080

# Port list alternative
port 80 or port 443 or port 22 or port 21
```

## Advanced Filter Combinations

### Complex Logical Operations
```bash
# Web traffic from specific subnet
(port 80 or port 443) and src net 192.168.1.0/24

# Non-web traffic to external hosts
not (port 80 or port 443) and not src net 192.168.0.0/16

# Database traffic
port 3306 or port 5432 or port 1521 or port 1433
```

### Time-based Considerations
```bash
# Capture only during business hours (requires external scripting)
# Use with cron jobs or scheduled captures

# High-volume traffic detection
len > 1000  # Packets larger than 1000 bytes
```

### Security-focused Filters
```bash
# Potential port scans
tcp[tcpflags] & tcp-syn != 0 and tcp[tcpflags] & tcp-ack = 0

# Failed connections
tcp[tcpflags] & tcp-rst != 0

# Suspicious traffic patterns
port 23 or port 135 or port 139 or port 445
```

## Performance Considerations

### Filter Efficiency

1. **Specific vs. General**: More specific filters reduce processing overhead
2. **Early Filtering**: Place most restrictive conditions first
3. **Avoid Complex Expressions**: Simple filters perform better

### Recommended Practices

```bash
# Good: Specific and efficient
host 192.168.1.100 and port 80

# Less efficient: Too broad
port > 1000

# Good: Protocol-specific
tcp and port 443

# Less efficient: All traffic
ip
```

### Buffer Size Optimization

- **Small captures**: 1-5 MB buffer
- **Medium captures**: 5-20 MB buffer
- **Large captures**: 20-100 MB buffer
- **High-speed networks**: Maximum buffer size

## Troubleshooting

### Common Issues

1. **Invalid Syntax**
   - Check parentheses matching
   - Verify operator spelling
   - Ensure proper spacing

2. **No Traffic Captured**
   - Verify interface selection
   - Check filter specificity
   - Confirm network activity

3. **Performance Issues**
   - Simplify filter expressions
   - Increase buffer size
   - Use more specific filters

### Testing Filters

```bash
# Test with tcpdump command line
tcpdump -i eth0 -n "your_filter_here"

# Validate syntax
tcpdump -d "your_filter_here"
```

### Debug Information

The SEA utility provides:
- Real-time command preview
- Filter validation
- Capture statistics
- Error messages in output console

## Practical Usage Scenarios

### Scenario 1: Web Server Monitoring
**Objective**: Monitor all HTTP/HTTPS traffic to a specific web server

```bash
# Basic web traffic
host 192.168.1.100 and (port 80 or port 443)

# Include only incoming requests
dst host 192.168.1.100 and (port 80 or port 443)

# Exclude internal management traffic
host 192.168.1.100 and (port 80 or port 443) and not src net 192.168.1.0/24
```

**Use Case**: Analyzing external access patterns, detecting potential attacks, monitoring server load.

### Scenario 2: Database Security Monitoring
**Objective**: Monitor database connections and detect suspicious access

```bash
# MySQL traffic
port 3306

# PostgreSQL from specific subnet only
port 5432 and src net 10.0.0.0/8

# Multiple database types with source restriction
(port 3306 or port 5432 or port 1521) and not src host 192.168.1.50

# Failed connection attempts (RST packets)
port 3306 and tcp[tcpflags] & tcp-rst != 0
```

**Use Case**: Database security auditing, connection monitoring, intrusion detection.

### Scenario 3: Network Troubleshooting
**Objective**: Diagnose connectivity issues and network problems

```bash
# ICMP traffic for ping analysis
icmp

# DNS resolution issues
port 53

# TCP connection establishment
tcp[tcpflags] & tcp-syn != 0

# Network unreachable messages
icmp[icmptype] = icmp-unreach

# Large packet analysis
len > 1500
```

**Use Case**: Network diagnostics, latency analysis, packet loss investigation.

### Scenario 4: Security Incident Response
**Objective**: Capture evidence during security incidents

```bash
# Suspicious port scanning
tcp[tcpflags] & tcp-syn != 0 and tcp[tcpflags] & tcp-ack = 0

# Common attack vectors
port 23 or port 135 or port 139 or port 445 or port 1433

# Outbound connections from compromised host
src host 192.168.1.75 and not dst net 192.168.0.0/16

# File transfer protocols
port 21 or port 22 or port 69 or port 873

# Encrypted tunneling
port 443 or port 993 or port 995
```

**Use Case**: Forensic analysis, malware communication detection, data exfiltration monitoring.

### Scenario 5: Application Performance Monitoring
**Objective**: Monitor specific application traffic patterns

```bash
# Web application on custom port
port 8080 and host 192.168.1.200

# API traffic analysis
port 8443 and tcp[((tcp[12:1] & 0xf0) >> 2):4] = 0x504f5354

# Microservices communication
(port 8080 or port 8081 or port 8082) and net 172.16.0.0/16

# Load balancer traffic
dst host 192.168.1.10 and (port 80 or port 443)
```

**Use Case**: Application debugging, performance analysis, service mesh monitoring.

### Scenario 6: Compliance and Auditing
**Objective**: Capture traffic for regulatory compliance

```bash
# All encrypted traffic
port 443 or port 993 or port 995 or port 22

# Financial data protocols
port 443 and host bank.example.com

# Email traffic for compliance
port 25 or port 110 or port 143 or port 993 or port 995

# Exclude routine monitoring traffic
not (port 161 or port 162 or port 514)
```

**Use Case**: Regulatory compliance, audit trails, data protection monitoring.

### Scenario 7: IoT Device Monitoring
**Objective**: Monitor Internet of Things device communications

```bash
# IoT subnet traffic
net 192.168.100.0/24

# MQTT protocol
port 1883 or port 8883

# CoAP protocol
port 5683

# Exclude normal IoT traffic, focus on anomalies
net 192.168.100.0/24 and not (port 1883 or port 5683)

# IoT devices communicating externally
src net 192.168.100.0/24 and not dst net 192.168.0.0/16
```

**Use Case**: IoT security monitoring, device behavior analysis, anomaly detection.

### Scenario 8: VoIP and Real-time Communications
**Objective**: Monitor voice and video communications

```bash
# SIP signaling
port 5060 or port 5061

# RTP media streams
portrange 10000-20000

# Skype/Teams traffic
port 443 and host teams.microsoft.com

# VoIP quality analysis
udp and portrange 16384-32767
```

**Use Case**: VoIP troubleshooting, call quality analysis, unified communications monitoring.

### Scenario 9: Cloud Service Monitoring
**Objective**: Monitor traffic to cloud services

```bash
# AWS traffic
host amazonaws.com or net 52.0.0.0/8

# Office 365 traffic
port 443 and (host outlook.office365.com or host teams.microsoft.com)

# Google Workspace
port 443 and host google.com

# Exclude CDN traffic, focus on API calls
port 443 and not (host cloudfront.net or host akamai.net)
```

**Use Case**: Cloud usage monitoring, bandwidth analysis, service dependency mapping.

### Scenario 10: Development Environment Monitoring
**Objective**: Monitor development and testing traffic

```bash
# Development web servers
portrange 3000-9000

# Database development instances
port 3306 or port 5432 or port 27017

# API testing traffic
port 8080 and tcp[((tcp[12:1] & 0xf0) >> 2):4] = 0x47455420

# Container orchestration
port 2376 or port 6443 or port 8080

# Version control traffic
port 22 and host github.com
```

**Use Case**: Development workflow analysis, testing environment monitoring, CI/CD pipeline debugging.

## Filter Combination Strategies

### Progressive Filtering
Start broad and narrow down:

```bash
# Step 1: All traffic to/from host
host 192.168.1.100

# Step 2: Add protocol restriction
host 192.168.1.100 and tcp

# Step 3: Add port restriction
host 192.168.1.100 and tcp and port 80

# Step 4: Add direction restriction
dst host 192.168.1.100 and tcp and port 80
```

### Exclusion Filtering
Capture everything except specific traffic:

```bash
# Everything except SSH management
not (port 22 and host 192.168.1.1)

# All traffic except internal DNS
not (port 53 and net 192.168.1.0/24)

# Exclude monitoring and backup traffic
not (port 161 or port 162 or port 873)
```

### Time-based Considerations
While BPF doesn't support time directly, combine with capture scheduling:

```bash
# Business hours web traffic (use with scheduled captures)
port 80 or port 443

# After-hours suspicious activity
port 22 or port 3389 or port 23

# Weekend maintenance windows
port 22 and host 192.168.1.1
```

## Best Practices

1. **Start Simple**: Begin with basic filters and add complexity
2. **Test First**: Validate filters before long captures
3. **Document Filters**: Keep records of useful filter expressions
4. **Monitor Performance**: Watch for dropped packets
5. **Use Appropriate Buffer**: Size buffer for expected traffic volume
6. **Scenario Planning**: Prepare filters for common monitoring scenarios
7. **Regular Review**: Update filters based on network changes
8. **Combine with Metadata**: Use descriptive capture names and metadata

## Integration with SEA

### Command Generation
The SEA utility automatically generates tcpdump commands based on:
- Selected interface
- BPF filter expression
- Advanced parameters (snapshot length, buffer size, etc.)
- Output file location

### Metadata Recording
Each capture includes metadata with:
- Filter expression used
- Capture parameters
- Start/end timestamps
- File information and hashes

### Output Formats
- **PCAP files**: Standard packet capture format
- **JSON metadata**: Capture session information
- **Console output**: Real-time capture statistics

---

*This documentation covers the BPF filtering capabilities of the SEA Network Capture Utility. For additional support or advanced use cases, refer to the tcpdump manual or Berkeley Packet Filter documentation.*