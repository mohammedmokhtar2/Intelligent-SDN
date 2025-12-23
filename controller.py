

#PYTHONPATH=. python ~/pox/pox.py log.level --DEBUG controller


#!/usr/bin/env python
"""
SDN Controller - Final Project Version
- Implements Congestion Management Phases 1-4 (Rerouting & Stabilization)
- Implements Phase 5 (Smart Load Balancing Failsafe)
- Fixes Iperf Reporting by installing bidirectional paths
"""

import sys
import time
import threading
from collections import defaultdict, deque

from pox.core import core
import pox.openflow.libopenflow_01 as of
from pox.lib.addresses import IPAddr, EthAddr
from pox.lib.packet.ethernet import ethernet
from pox.lib.packet.arp import arp
from pox.lib.packet.ipv4 import ipv4
from pox.lib.packet.udp import udp
from pox.lib.packet.tcp import tcp

log = core.getLogger()

class SmartController:
    def __init__(self):
        log.info("="*60)
        log.info("SDN PROJECT CONTROLLER: Adaptive & Load Balancing")
        log.info("Phases 1-4: Reroute & Stabilize")
        log.info("Phase 5: Smart Load Balancing (Failsafe)")
        log.info("="*60)
        
        self.switches = {}
        self.port_stats = {}
        self.mac_to_port = {} 
        
        # --- TOPOLOGY DEFINITION ---
        self.adjacency = {
            1: {2:2, 4:3}, 2: {1:2, 3:3, 5:4}, 3: {2:2, 6:3},
            4: {5:2, 1:3, 6:4}, 5: {4:2, 6:3, 2:4}, 6: {5:2, 3:3, 4:4}
        }
        self.host_map = {
            1: {'sw': 1, 'port': 1}, 2: {'sw': 4, 'port': 1},
            3: {'sw': 2, 'port': 1}, 4: {'sw': 5, 'port': 1},
            5: {'sw': 3, 'port': 1}, 6: {'sw': 6, 'port': 1}
        }
        
        # --- CONFIGURATION ---
        self.THRESHOLD_NORMAL = 0.70  # 70% Limit for Primary Path
        self.THRESHOLD_HIGH = 0.98    # 98% Limit for Alt 2 (Allows Stabilization)
        self.MONITOR_INTERVAL = 2     # Check every 2 seconds
        self.PERSISTENCE = 2          # Require 2 bad checks to trigger
        self.congestion_count = defaultdict(int)
        
        # --- PATH DEFINITIONS ---
        self.te_paths = {
            1: {'name': 'Primary (S1-S2-S3)', 'route': [1, 2, 3, 6]},
            2: {'name': 'Alt 1 (S1-S4-S5)',   'route': [1, 4, 5, 6]},
            3: {'name': 'Alt 2 (S1-S4-S6)',   'route': [1, 4, 6]}
        }
        self.current_path_id = 1
        
        # --- LOGIC STATE ---
        self.reroute_attempts = 0
        self.load_balancing_mode = False

        # Start Monitoring Thread
        t = threading.Thread(target=self._monitor_network)
        t.daemon = True
        t.start()

    def _get_shortest_path(self, src, dst):
        """BFS for normal traffic (Pings)"""
        if src == dst: return []
        queue = deque([(src, [src])])
        visited = set([src])
        while queue:
            (node, path) = queue.popleft()
            if node == dst: return path
            if node in self.adjacency:
                for neighbor in self.adjacency[node]:
                    if neighbor not in visited:
                        visited.add(neighbor)
                        queue.append((neighbor, path + [neighbor]))
        return []

    def _handle_ConnectionUp(self, event):
        self.switches[event.dpid] = event.connection

    def _monitor_network(self):
        time.sleep(3) # Wait for switches to connect
        while True:
            try:
                for conn in self.switches.values():
                    conn.send(of.ofp_stats_request(body=of.ofp_port_stats_request()))
                time.sleep(self.MONITOR_INTERVAL)
            except: pass

    def _handle_PortStatsReceived(self, event):
        # If Load Balancing is active, we expect high load, so stop monitoring congestion
        if self.load_balancing_mode: return

        curr_time = time.time()
        for stat in event.stats:
            if stat.port_no > of.OFPP_MAX: continue
            key = (event.dpid, stat.port_no)
            total_bytes = stat.tx_bytes + stat.rx_bytes
            
            if key in self.port_stats:
                last_bytes, last_time = self.port_stats[key]
                time_diff = curr_time - last_time
                if time_diff > 0:
                    # Calculate Bandwidth in Gbps
                    util = ((total_bytes - last_bytes) * 8) / time_diff / 1000000000.0
                    
                    # === ADAPTIVE THRESHOLD LOGIC ===
                    # Use 70% normally.
                    # Use 98% ONLY if we are already on Alt 2 (Path 3)
                    # This prevents the 95.3% utilization from triggering a failure
                    current_limit = self.THRESHOLD_NORMAL
                    if self.current_path_id == 3:
                        current_limit = self.THRESHOLD_HIGH
                    
                    if util > current_limit:
                        self.congestion_count[key] += 1
                        if self.congestion_count[key] >= self.PERSISTENCE:
                            log.warning("Congestion s%d-p%d: %.1f%% (Limit: %.0f%%)", 
                                       event.dpid, stat.port_no, util*100, current_limit*100)
                            self._trigger_reroute()
                    else:
                        self.congestion_count[key] = 0
            self.port_stats[key] = (total_bytes, curr_time)

    def _trigger_reroute(self):
        self.reroute_attempts += 1
        log.info("Congestion Event #%d detected.", self.reroute_attempts)
        
        if self.reroute_attempts <= 3:
            # === PHASE 3: REROUTING ===
            self.current_path_id = (self.current_path_id % 3) + 1
            new_path = self.te_paths[self.current_path_id]
            log.info(">>> Attempting Reroute to %s", new_path['name'])
            
            # Install FORWARD path (H1 -> H6)
            self._install_path('10.0.0.1', '10.0.0.6', new_path['route'])
            
            # === FIX: Install REVERSE path (H6 -> H1) for ACKs ===
            self._install_path('10.0.0.6', '10.0.0.1', new_path['route'][::-1])
            
            self.congestion_count.clear()
            
        else:
            # === PHASE 5: LOAD BALANCING (FAILSAFE) ===
            if not self.load_balancing_mode:
                log.info("!!!" + "="*40 + "!!!")
                log.info("MAX ATTEMPTS (Even Alt 2 Failed). ACTIVATING LOAD BALANCING.")
                log.info("!!!" + "="*40 + "!!!")
                self.load_balancing_mode = True
                # Clear old rules to allow splitting
                self._remove_all_flows('10.0.0.1', '10.0.0.6')

    def _handle_PacketIn(self, event):
        packet = event.parsed
        if not packet.parsed: return
        
        # ARP Proxy (Essential for connectivity)
        if isinstance(packet.next, arp):
            self._handle_arp(event, packet)
            return

        if isinstance(packet.next, ipv4):
            ip = packet.next
            src, dst = str(ip.srcip), str(ip.dstip)
            
            # === H1 -> H6 TRAFFIC HANDLING ===
            if src == '10.0.0.1' and dst == '10.0.0.6':
                
                if self.load_balancing_mode:
                    # === SMART SPLIT LOGIC ===
                    pkt_layer = ip.next
                    src_port = 0
                    if isinstance(pkt_layer, udp) or isinstance(pkt_layer, tcp):
                        src_port = pkt_layer.srcport
                    
                    # Even Ports -> Path 1 (Primary), Odd Ports -> Path 2 (Alt 1)
                    if src_port % 2 == 0:
                        path = self.te_paths[1]['route'] 
                    else:
                        path = self.te_paths[2]['route']
                    
                    self._install_microflow(ip, pkt_layer, path)
                    self._forward_packet(event, path)
                    
                else:
                    # === NORMAL REROUTING MODE ===
                    path = self.te_paths[self.current_path_id]['route']
                    
                    # Install Forward AND Reverse rules (for ACKs)
                    self._install_path(src, dst, path)
                    self._install_path(dst, src, path[::-1])
                    
                    self._forward_packet(event, path)
                return

            # === ALL OTHER TRAFFIC (Shortest Path) ===
            self._route_shortest_path(event, ip)

    def _install_path(self, src, dst, path):
        """Installs a standard flow rule for the entire IP pair"""
        match = of.ofp_match()
        match.dl_type = 0x800
        match.nw_src = IPAddr(src)
        match.nw_dst = IPAddr(dst)
        self._send_flow_mod(match, path)

    def _install_microflow(self, ip_pkt, transport_pkt, path):
        """Installs a specific rule for one connection (IP + Port)"""
        match = of.ofp_match()
        match.dl_type = 0x800
        match.nw_src = ip_pkt.srcip
        match.nw_dst = ip_pkt.dstip
        match.nw_proto = ip_pkt.protocol
        if isinstance(transport_pkt, udp) or isinstance(transport_pkt, tcp):
             match.tp_src = transport_pkt.srcport
             match.tp_dst = transport_pkt.dstport
        self._send_flow_mod(match, path, priority=200)

    def _send_flow_mod(self, match, path, priority=100):
        for i, curr_sw in enumerate(path):
            if curr_sw not in self.switches: continue
            
            # Determine output port
            if i == len(path) - 1: 
                out_port = 1 # Host is always on port 1
            else: 
                out_port = self.adjacency[curr_sw][path[i+1]]
                
            msg = of.ofp_flow_mod()
            msg.match = match
            msg.priority = priority
            msg.actions.append(of.ofp_action_output(port=out_port))
            self.switches[curr_sw].send(msg)

    def _forward_packet(self, event, path):
        dpid = event.dpid
        if dpid in path:
            idx = path.index(dpid)
            if idx == len(path)-1: out_port = 1
            else: out_port = self.adjacency[dpid][path[idx+1]]
            
            msg = of.ofp_packet_out()
            msg.data = event.ofp
            msg.actions.append(of.ofp_action_output(port=out_port))
            event.connection.send(msg)

    def _remove_all_flows(self, src, dst):
        match = of.ofp_match()
        match.dl_type = 0x800
        match.nw_src = IPAddr(src)
        match.nw_dst = IPAddr(dst)
        msg = of.ofp_flow_mod(command=of.OFPFC_DELETE)
        msg.match = match
        for conn in self.switches.values():
            conn.send(msg)

    def _handle_arp(self, event, packet):
        arp_req = packet.next
        if arp_req.opcode == arp.REQUEST:
            dst_ip = str(arp_req.protodst)
            try:
                host_id = int(dst_ip.split('.')[-1])
                mac_reply = "00:00:00:00:00:%02d" % host_id
                reply = arp()
                reply.opcode = arp.REPLY
                reply.hwdst = arp_req.hwsrc
                reply.protodst = arp_req.protosrc
                reply.hwsrc = EthAddr(mac_reply)
                reply.protosrc = arp_req.protodst
                ether = ethernet()
                ether.type = ethernet.ARP_TYPE
                ether.src = EthAddr(mac_reply)
                ether.dst = packet.src
                ether.payload = reply
                msg = of.ofp_packet_out()
                msg.data = ether.pack()
                msg.actions.append(of.ofp_action_output(port=event.port))
                event.connection.send(msg)
            except: pass

    def _route_shortest_path(self, event, ip_pkt):
        dpid = event.dpid
        try:
            dst_id = int(str(ip_pkt.dstip).split('.')[-1])
            target = self.host_map.get(dst_id)
            if target:
                path = self._get_shortest_path(dpid, target['sw'])
                if dpid == target['sw']: out_port = target['port']
                elif len(path) > 1: out_port = self.adjacency[dpid][path[1]]
                else: return
                msg = of.ofp_packet_out()
                msg.data = event.ofp
                msg.actions.append(of.ofp_action_output(port=out_port))
                event.connection.send(msg)
        except: pass

def launch():
    core.registerNew(SmartController)
    core.openflow.addListenerByName("ConnectionUp", core.SmartController._handle_ConnectionUp)
    core.openflow.addListenerByName("PacketIn", core.SmartController._handle_PacketIn)
    core.openflow.addListenerByName("PortStatsReceived", core.SmartController._handle_PortStatsReceived)