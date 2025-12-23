

#***************************************************************working**********************************************************

#!/usr/bin/env python
"""
POX Controller for SDN Congestion Management
Runs in Python 2.7 virtual environment
"""

# import sys
# import time
# import threading
# from collections import defaultdict

# from pox.core import core
# import pox.openflow.libopenflow_01 as of
# from pox.lib.util import dpidToStr
# from pox.lib.addresses import IPAddr

# log = core.getLogger()

# class CongestionController:
#     def __init__(self):
#         log.info("="*60)
#         log.info("SDN CONGESTION CONTROLLER")
#         log.info("="*60)
        
#         self.switches = {}
#         self.mac_to_port = defaultdict(dict)
#         self.port_stats = {}
#         self.utilization = {}
        
#         self.THRESHOLD = 0.70  # 70% threshold
#         self.MONITOR_INTERVAL = 3
#         self.PERSISTENCE = 2 
        
#         # === DEFINED PATHS ===
#         self.paths = {
#             1: {'name': 'Primary (S1-S2-S3-S6)', 'route': [1, 2, 3, 6], 'active': True},
#             2: {'name': 'Alt 1 (S1-S4-S5-S6)',   'route': [1, 4, 5, 6], 'active': True},
#             3: {'name': 'Alt 2 (S1-S4-S6)',      'route': [1, 4, 6],    'active': True}
#         }
        
#         self.active_flows = {}
#         self.congestion_count = defaultdict(int)
        
#         # Start monitoring thread (Fixed for Python 2.7)
#         t = threading.Thread(target=self._monitor_network)
#         t.daemon = True
#         t.start()
    
#     def _handle_ConnectionUp(self, event):
#         self.switches[event.dpid] = event.connection
#         log.info("Switch s%d connected", event.dpid)
    
#     def _monitor_network(self):
#         time.sleep(5)
#         while True:
#             try:
#                 for conn in self.switches.values():
#                     if conn:
#                         conn.send(of.ofp_stats_request(body=of.ofp_port_stats_request()))
#                 time.sleep(self.MONITOR_INTERVAL)
#             except Exception as e:
#                 log.error("Monitoring error: %s", e)
    
#     def _handle_PortStatsReceived(self, event):
#         current_time = time.time()
#         for stat in event.stats:
#             if stat.port_no > of.OFPP_MAX: continue
            
#             key = (event.dpid, stat.port_no)
#             total_bytes = stat.tx_bytes + stat.rx_bytes
            
#             if key in self.port_stats:
#                 last_bytes, last_time = self.port_stats[key]
#                 time_diff = current_time - last_time
                
#                 if time_diff > 0:
#                     bps = ((total_bytes - last_bytes) * 8) / time_diff
#                     util = bps / 1000000000.0  # 1 Gbps link
                    
#                     if util > self.THRESHOLD:
#                         self.congestion_count[key] += 1
#                         if self.congestion_count[key] >= self.PERSISTENCE:
#                             log.warning("CONGESTION on s%d-p%d: %.1f%%", event.dpid, stat.port_no, util*100)
#                             self._handle_congestion(event.dpid)
#                     else:
#                         self.congestion_count[key] = 0
            
#             self.port_stats[key] = (total_bytes, current_time)
    
#     def _handle_congestion(self, dpid):
#         flow = ('10.0.0.1', '10.0.0.6')
#         current_path = self.active_flows.get(flow, 1)
        
#         # Simple algorithm: Cycle to the next available path
#         # If current is 1, try 2. If 2, try 3. If 3, try 1.
#         new_path_id = (current_path % 3) + 1
        
#         path_name = self.paths[new_path_id]['name']
#         log.info("REROUTING Flow to %s", path_name)
        
#         self._install_path(flow, new_path_id)
#         if flow in self.active_flows:
#             self._remove_path(flow) # Remove old rules
        
#         self.active_flows[flow] = new_path_id
#         # Reset counters to prevent immediate bouncing
#         self.congestion_count.clear()
    
#     def _install_path(self, flow, path_id):
#         src_ip, dst_ip = flow
#         path = self.paths[path_id]['route']
        
#         # === PORT MAPPING UPDATE ===
#         # Update this map to include the new S4-S6 link
#         # S4 now connects to: H2(1), S5(2), S1(3), S6(4)
#         # S6 now connects to: H6(1), S5(2), S3(3), S4(4)
#         port_map = {
#             # S1 connections
#             (1, 2): 2, (1, 4): 3,
#             # S2 connections
#             (2, 1): 2, (2, 3): 3, (2, 5): 4,
#             # S3 connections
#             (3, 2): 2, (3, 6): 3,
#             # S4 connections
#             (4, 1): 3, (4, 5): 2, (4, 6): 4, # Added (4,6)
#             # S5 connections
#             (5, 4): 2, (5, 6): 3, (5, 2): 4,
#             # S6 connections
#             (6, 3): 3, (6, 5): 2, (6, 4): 4  # Added (6,4)
#         }
        
#         for i in range(len(path) - 1):
#             curr = path[i]
#             nxt = path[i + 1]
#             if curr in self.switches:
#                 out_port = port_map.get((curr, nxt))
#                 if out_port:
#                     msg = of.ofp_flow_mod()
#                     msg.match.dl_type = 0x800 # IPv4
#                     msg.match.nw_src = IPAddr(src_ip)
#                     msg.match.nw_dst = IPAddr(dst_ip)
#                     msg.actions.append(of.ofp_action_output(port=out_port))
#                     self.switches[curr].send(msg)

#     def _remove_path(self, flow):
#         src_ip, dst_ip = flow
#         msg = of.ofp_flow_mod(command=of.OFPFC_DELETE_STRICT)
#         msg.match.dl_type = 0x800
#         msg.match.nw_src = IPAddr(src_ip)
#         msg.match.nw_dst = IPAddr(dst_ip)
#         for conn in self.switches.values():
#             conn.send(msg)

#     def _handle_PacketIn(self, event):
#         packet = event.parsed
#         if packet.type == packet.IP_TYPE:
#             src = str(packet.payload.srcip)
#             dst = str(packet.payload.dstip)
#             # Install initial Primary path for elephant flow
#             if src == '10.0.0.1' and dst == '10.0.0.6':
#                 if (src, dst) not in self.active_flows:
#                     log.info("Installing Primary Path for Elephant Flow")
#                     self.active_flows[(src, dst)] = 1
#                     self._install_path((src, dst), 1)
        
#         # Standard flooding for ARP/Connectivity
#         msg = of.ofp_packet_out()
#         msg.data = event.ofp
#         msg.actions.append(of.ofp_action_output(port=of.OFPP_FLOOD))
#         msg.in_port = event.port
#         event.connection.send(msg)

# def launch():
#     core.registerNew(CongestionController)
#     core.openflow.addListenerByName("ConnectionUp", core.CongestionController._handle_ConnectionUp)
#     core.openflow.addListenerByName("PacketIn", core.CongestionController._handle_PacketIn)
#     core.openflow.addListenerByName("PortStatsReceived", core.CongestionController._handle_PortStatsReceived)



#****************************************************THE BEST**********************************




# #!/usr/bin/env python
# """
# Final SDN Controller
# - Fixes PingAll (Correct Port Mapping)
# - Maintains Congestion Management for H1->H6
# """

# import sys
# import time
# import threading
# from collections import defaultdict, deque

# from pox.core import core
# import pox.openflow.libopenflow_01 as of
# from pox.lib.util import dpidToStr
# from pox.lib.addresses import IPAddr, EthAddr
# from pox.lib.packet.ethernet import ethernet
# from pox.lib.packet.arp import arp
# from pox.lib.packet.ipv4 import ipv4

# log = core.getLogger()

# class CongestionController:
#     def __init__(self):
#         log.info("="*60)
#         log.info("FINAL CONTROLLER (Fixed Ports + Anti-Loop)")
#         log.info("="*60)
        
#         self.switches = {}
#         self.port_stats = {}
#         self.mac_to_port = {} 
        
#         # === 1. CORRECTED TOPOLOGY MAP (Based on your topology.py) ===
#         # Format: {Switch: {NeighborSwitch: Port}}
#         self.adjacency = {
#             1: {2:2, 4:3},          # S1: H1(1), S2(2), S4(3)
#             2: {1:2, 3:3, 5:4},     # S2: H3(1), S1(2), S3(3), S5(4)
#             3: {2:2, 6:3},          # S3: H5(1), S2(2), S6(3)
#             4: {5:2, 1:3, 6:4},     # S4: H2(1), S5(2), S1(3), S6(4)
#             5: {4:2, 6:3, 2:4},     # S5: H4(1), S4(2), S6(3), S2(4)
#             6: {5:2, 3:3, 4:4}      # S6: H6(1), S5(2), S3(3), S4(4)
#         }
        
#         # === 2. HOST MAP (For Routing Pings) ===
#         # Maps Host IP suffix to (Switch, Port)
#         # H1(10.0.0.1) -> S1, Port 1
#         # H2(10.0.0.2) -> S4, Port 1
#         # etc...
#         self.host_map = {
#             1: {'sw': 1, 'port': 1},
#             2: {'sw': 4, 'port': 1},
#             3: {'sw': 2, 'port': 1},
#             4: {'sw': 5, 'port': 1},
#             5: {'sw': 3, 'port': 1},
#             6: {'sw': 6, 'port': 1}
#         }
        
#         # Congestion Settings
#         self.THRESHOLD = 0.70
#         self.MONITOR_INTERVAL = 3
#         self.PERSISTENCE = 2
#         self.congestion_count = defaultdict(int)
        
#         # === 3. ELEPHANT FLOW PATHS (Updated Ports) ===
#         # Note: 'route' is list of switches. The _install_route func 
#         # will use self.adjacency to find the correct ports automatically.
#         self.te_paths = {
#             1: {'name': 'Primary (S1-S2-S3-S6)', 'route': [1, 2, 3, 6]},
#             2: {'name': 'Alt 1 (S1-S4-S5-S6)',   'route': [1, 4, 5, 6]},
#             3: {'name': 'Alt 2 (S1-S4-S6)',      'route': [1, 4, 6]}
#         }
#         self.current_te_path = 1

#         # Start Monitoring
#         t = threading.Thread(target=self._monitor_network)
#         t.daemon = True
#         t.start()

#     def _get_shortest_path(self, src_dpid, dst_dpid):
#         """Finds shortest path for normal traffic (Pings)"""
#         if src_dpid == dst_dpid: return []
#         queue = deque([(src_dpid, [src_dpid])])
#         visited = set([src_dpid])
        
#         while queue:
#             (node, path) = queue.popleft()
#             if node == dst_dpid: return path
            
#             if node in self.adjacency:
#                 for neighbor in self.adjacency[node]:
#                     if neighbor not in visited:
#                         visited.add(neighbor)
#                         queue.append((neighbor, path + [neighbor]))
#         return []

#     def _handle_ConnectionUp(self, event):
#         self.switches[event.dpid] = event.connection
#         log.info("Switch s%d connected", event.dpid)

#     def _monitor_network(self):
#         time.sleep(5)
#         while True:
#             try:
#                 for conn in self.switches.values():
#                     conn.send(of.ofp_stats_request(body=of.ofp_port_stats_request()))
#                 time.sleep(self.MONITOR_INTERVAL)
#             except:
#                 pass

#     def _handle_PortStatsReceived(self, event):
#         curr_time = time.time()
#         for stat in event.stats:
#             if stat.port_no > of.OFPP_MAX: continue
#             key = (event.dpid, stat.port_no)
#             total_bytes = stat.tx_bytes + stat.rx_bytes
            
#             if key in self.port_stats:
#                 last_bytes, last_time = self.port_stats[key]
#                 time_diff = curr_time - last_time
#                 if time_diff > 0:
#                     # Calculate Bandwidth (Mbps)
#                     bps = ((total_bytes - last_bytes) * 8) / time_diff
#                     # Normalize to 1 Gbps link (10^9 bits)
#                     util = bps / 1000000000.0
                    
#                     if util > self.THRESHOLD:
#                         self.congestion_count[key] += 1
#                         if self.congestion_count[key] >= self.PERSISTENCE:
#                             log.warning("CONGESTION s%d-p%d: %.1f%%", event.dpid, stat.port_no, util*100)
#                             self._handle_congestion()
#                     else:
#                         self.congestion_count[key] = 0
#             self.port_stats[key] = (total_bytes, curr_time)

#     def _handle_congestion(self):
#         # Cycle Paths: 1 -> 2 -> 3 -> 1
#         self.current_te_path = (self.current_te_path % 3) + 1
#         new_path = self.te_paths[self.current_te_path]
        
#         log.info("REROUTING Elephant Flow to %s: %s", 
#                  new_path['name'], new_path['route'])
        
#         # Re-install rules for the elephant flow
#         self._install_route('10.0.0.1', '10.0.0.6', new_path['route'])
        
#         # Clear counters to avoid instant bouncing
#         self.congestion_count.clear()

#     def _install_route(self, src_ip, dst_ip, path):
#         """Installs static flow rules for H1->H6"""
#         match = of.ofp_match()
#         match.dl_type = 0x800
#         match.nw_src = IPAddr(src_ip)
#         match.nw_dst = IPAddr(dst_ip)
        
#         for i, curr_sw in enumerate(path):
#             if curr_sw not in self.switches: continue
            
#             # Find Output Port
#             if i == len(path) - 1:
#                 # Last switch (S6) -> Output to Host H6 (Port 1)
#                 out_port = 1
#             else:
#                 # Intermediate switch -> Output to Next Switch
#                 next_sw = path[i+1]
#                 out_port = self.adjacency[curr_sw][next_sw]
            
#             msg = of.ofp_flow_mod()
#             msg.match = match
#             msg.actions.append(of.ofp_action_output(port=out_port))
#             msg.priority = 100 # High priority
#             self.switches[curr_sw].send(msg)

#     def _handle_PacketIn(self, event):
#         packet = event.parsed
#         if not packet.parsed: return
        
#         dpid = event.dpid
        
#         # --- 1. ARP PROXY (Vital for fixing PingAll) ---
#         if isinstance(packet.next, arp):
#             arp_req = packet.next
#             if arp_req.opcode == arp.REQUEST:
#                 # Fake a reply for any 10.0.0.x address
#                 dst_ip = str(arp_req.protodst)
#                 try:
#                     host_id = int(dst_ip.split('.')[-1])
#                     mac_reply = "00:00:00:00:00:%02d" % host_id
                    
#                     reply = arp()
#                     reply.opcode = arp.REPLY
#                     reply.hwdst = arp_req.hwsrc
#                     reply.protodst = arp_req.protosrc
#                     reply.hwsrc = EthAddr(mac_reply)
#                     reply.protosrc = arp_req.protodst
                    
#                     ether = ethernet()
#                     ether.type = ethernet.ARP_TYPE
#                     ether.src = EthAddr(mac_reply)
#                     ether.dst = packet.src
#                     ether.payload = reply
                    
#                     msg = of.ofp_packet_out()
#                     msg.data = ether.pack()
#                     msg.actions.append(of.ofp_action_output(port=event.port))
#                     event.connection.send(msg)
#                     return
#                 except: pass
#             return

#         # --- 2. IP ROUTING ---
#         if isinstance(packet.next, ipv4):
#             ip_pkt = packet.next
#             src = str(ip_pkt.srcip)
#             dst = str(ip_pkt.dstip)
            
#             # A) Special Handling for H1->H6 (Congestion Project)
#             if src == '10.0.0.1' and dst == '10.0.0.6':
#                 # Install the current active path
#                 path = self.te_paths[self.current_te_path]['route']
#                 self._install_route(src, dst, path)
                
#                 # Forward this specific packet now
#                 try:
#                     if dpid in path:
#                         idx = path.index(dpid)
#                         if idx == len(path)-1: out_port = 1 # To Host
#                         else: out_port = self.adjacency[dpid][path[idx+1]]
                        
#                         msg = of.ofp_packet_out()
#                         msg.data = event.ofp
#                         msg.actions.append(of.ofp_action_output(port=out_port))
#                         event.connection.send(msg)
#                 except: pass
#                 return

#             # B) Standard Shortest Path for everything else (Pings)
#             try:
#                 dst_id = int(dst.split('.')[-1])
#                 target_info = self.host_map.get(dst_id)
                
#                 if target_info:
#                     target_sw = target_info['sw']
#                     target_port = target_info['port']
                    
#                     # 1. Calculate path from current switch to target switch
#                     path = self._get_shortest_path(dpid, target_sw)
                    
#                     # 2. Determine output port
#                     out_port = None
#                     if dpid == target_sw:
#                         out_port = target_port
#                     elif len(path) > 1:
#                         next_sw = path[1]
#                         out_port = self.adjacency[dpid][next_sw]
                    
#                     # 3. Send Packet
#                     if out_port:
#                         msg = of.ofp_packet_out()
#                         msg.data = event.ofp
#                         msg.actions.append(of.ofp_action_output(port=out_port))
#                         event.connection.send(msg)
                        
#                         # Optional: Install flow to stop asking controller
#                         flow = of.ofp_flow_mod()
#                         flow.match.dl_type = 0x800
#                         flow.match.nw_dst = ip_pkt.dstip
#                         flow.actions.append(of.ofp_action_output(port=out_port))
#                         event.connection.send(flow)
#             except: pass

# def launch():
#     core.registerNew(CongestionController)
#     core.openflow.addListenerByName("ConnectionUp", core.CongestionController._handle_ConnectionUp)
#     core.openflow.addListenerByName("PacketIn", core.CongestionController._handle_PacketIn)
#     core.openflow.addListenerByName("PortStatsReceived", core.CongestionController._handle_PortStatsReceived)
















#PYTHONPATH=. python ~/pox/pox.py log.level --DEBUG controller


#*********************************************************LOAD BALANCER*********************












# #!/usr/bin/env python
# """
# SDN Controller - Load Balancing Capable
# - Reroutes 3 times on congestion.
# - If congestion persists, SPLITS the Elephant flow across two paths.
# """

# import sys
# import time
# import threading
# from collections import defaultdict, deque

# from pox.core import core
# import pox.openflow.libopenflow_01 as of
# from pox.lib.addresses import IPAddr, EthAddr
# from pox.lib.packet.ethernet import ethernet
# from pox.lib.packet.arp import arp
# from pox.lib.packet.ipv4 import ipv4
# from pox.lib.packet.udp import udp

# log = core.getLogger()

# class CongestionController:
#     def __init__(self):
#         log.info("="*60)
#         log.info("CONTROLLER: Reroute x3 -> Then Load Balance")
#         log.info("="*60)
        
#         self.switches = {}
#         self.port_stats = {}
#         self.mac_to_port = {}
        
#         # --- TOPOLOGY ---
#         self.adjacency = {
#             1: {2:2, 4:3}, 2: {1:2, 3:3, 5:4}, 3: {2:2, 6:3},
#             4: {5:2, 1:3, 6:4}, 5: {4:2, 6:3, 2:4}, 6: {5:2, 3:3, 4:4}
#         }
#         self.host_map = {
#             1: {'sw': 1, 'port': 1}, 2: {'sw': 4, 'port': 1},
#             3: {'sw': 2, 'port': 1}, 4: {'sw': 5, 'port': 1},
#             5: {'sw': 3, 'port': 1}, 6: {'sw': 6, 'port': 1}
#         }
        
#         # --- SETTINGS ---
#         self.THRESHOLD = 0.70
#         self.MONITOR_INTERVAL = 2
#         self.PERSISTENCE = 2
#         self.congestion_count = defaultdict(int)
        
#         # --- PATHS ---
#         self.te_paths = {
#             1: {'name': 'Primary (S1-S2-S3)', 'route': [1, 2, 3, 6]},
#             2: {'name': 'Alt 1 (S1-S4-S5)',   'route': [1, 4, 5, 6]},
#             3: {'name': 'Alt 2 (S1-S4-S6)',   'route': [1, 4, 6]}
#         }
#         self.current_path_id = 1
        
#         # --- NEW LOGIC VARIABLES ---
#         self.reroute_attempts = 0     # Counter for attempts
#         self.is_load_balancing = False # State flag

#         # Start Monitoring
#         t = threading.Thread(target=self._monitor_network)
#         t.daemon = True
#         t.start()

#     def _get_shortest_path(self, src, dst):
#         """BFS for normal traffic"""
#         if src == dst: return []
#         queue = deque([(src, [src])])
#         visited = set([src])
#         while queue:
#             (node, path) = queue.popleft()
#             if node == dst: return path
#             if node in self.adjacency:
#                 for neighbor in self.adjacency[node]:
#                     if neighbor not in visited:
#                         visited.add(neighbor)
#                         queue.append((neighbor, path + [neighbor]))
#         return []

#     def _handle_ConnectionUp(self, event):
#         self.switches[event.dpid] = event.connection

#     def _monitor_network(self):
#         time.sleep(3)
#         while True:
#             try:
#                 for conn in self.switches.values():
#                     conn.send(of.ofp_stats_request(body=of.ofp_port_stats_request()))
#                 time.sleep(self.MONITOR_INTERVAL)
#             except: pass

#     def _handle_PortStatsReceived(self, event):
#         curr_time = time.time()
#         for stat in event.stats:
#             if stat.port_no > of.OFPP_MAX: continue
#             key = (event.dpid, stat.port_no)
#             total_bytes = stat.tx_bytes + stat.rx_bytes
            
#             if key in self.port_stats:
#                 last_bytes, last_time = self.port_stats[key]
#                 time_diff = curr_time - last_time
#                 if time_diff > 0:
#                     util = ((total_bytes - last_bytes) * 8) / time_diff / 1000000000.0
                    
#                     if util > self.THRESHOLD:
#                         self.congestion_count[key] += 1
#                         if self.congestion_count[key] >= self.PERSISTENCE:
#                             log.warning("Congestion on s%d-p%d: %.1f%%", event.dpid, stat.port_no, util*100)
#                             self._decide_action()
#                     else:
#                         self.congestion_count[key] = 0
#             self.port_stats[key] = (total_bytes, curr_time)

#     def _decide_action(self):
#         # If we are already load balancing, ignore congestion (we expect high load)
#         if self.is_load_balancing:
#             log.info("Load Balancing Active - Ignoring Congestion Alert")
#             return

#         # Increment Attempt Counter
#         self.reroute_attempts += 1
#         log.info("Congestion Event #%d", self.reroute_attempts)

#         if self.reroute_attempts <= 3:
#             # STRATEGY 1: Reroute (Cycle Paths)
#             self._reroute_traffic()
#         else:
#             # STRATEGY 2: Load Balancing (Split Flow)
#             self._activate_load_balancing()

#     def _reroute_traffic(self):
#         # Cycle: 1 -> 2 -> 3 -> 1
#         self.current_path_id = (self.current_path_id % 3) + 1
#         new_path = self.te_paths[self.current_path_id]
        
#         log.info(">>> REROUTING to %s", new_path['name'])
#         self._install_route('10.0.0.1', '10.0.0.6', new_path['route'])
        
#         # Reset congestion counter to give new path time to settle
#         self.congestion_count.clear()

#     def _activate_load_balancing(self):
#         log.info("!!!" + "="*40 + "!!!")
#         log.info("MAX ATTEMPTS REACHED. ACTIVATING LOAD BALANCING.")
#         log.info("Splitting Elephant Flow across Primary and Alt 1")
#         log.info("!!!" + "="*40 + "!!!")
        
#         self.is_load_balancing = True
        
#         # Path 1: Primary (for UDP Port 5001)
#         path1 = self.te_paths[1]['route']
#         self._install_route('10.0.0.1', '10.0.0.6', path1, dst_port=5001)
        
#         # Path 2: Alt 1 (for UDP Port 5002)
#         path2 = self.te_paths[2]['route']
#         self._install_route('10.0.0.1', '10.0.0.6', path2, dst_port=5002)
        
#         # Clear counters
#         self.congestion_count.clear()

#     def _install_route(self, src_ip, dst_ip, path, dst_port=None):
#         """Installs rules. If dst_port is provided, matches specific UDP port."""
#         match = of.ofp_match()
#         match.dl_type = 0x800
#         match.nw_src = IPAddr(src_ip)
#         match.nw_dst = IPAddr(dst_ip)
        
#         if dst_port is not None:
#             match.nw_proto = 17 # UDP
#             match.tp_dst = dst_port # Match specific port (5001 or 5002)
        
#         for i, curr_sw in enumerate(path):
#             if curr_sw not in self.switches: continue
            
#             if i == len(path) - 1: out_port = 1
#             else:
#                 next_sw = path[i+1]
#                 out_port = self.adjacency[curr_sw][next_sw]
            
#             msg = of.ofp_flow_mod()
#             msg.match = match
#             msg.actions.append(of.ofp_action_output(port=out_port))
#             msg.priority = 200 if dst_port else 100 # Higher priority for split flows
#             self.switches[curr_sw].send(msg)

#     def _handle_PacketIn(self, event):
#         packet = event.parsed
#         if not packet.parsed: return
        
#         if isinstance(packet.next, arp):
#             self._handle_arp(event, packet)
#             return

#         if isinstance(packet.next, ipv4):
#             ip_pkt = packet.next
#             src, dst = str(ip_pkt.srcip), str(ip_pkt.dstip)
            
#             # H1->H6 Handling
#             if src == '10.0.0.1' and dst == '10.0.0.6':
#                 if self.is_load_balancing:
#                     # In LB mode, we rely on the specific flow rules installed
#                     # But for the very first packet, we need to flood or push carefully
#                     # Check UDP port to decide where to send THIS packet
#                     if isinstance(ip_pkt.next, udp):
#                         u = ip_pkt.next
#                         # Route based on port
#                         if u.dstport == 5002:
#                             path = self.te_paths[2]['route']
#                         else:
#                             path = self.te_paths[1]['route']
#                         self._forward_te_packet(event, path)
#                 else:
#                     # Normal Mode
#                     path = self.te_paths[self.current_path_id]['route']
#                     self._install_route(src, dst, path)
#                     self._forward_te_packet(event, path)
#                 return
            
#             # Normal Routing
#             self._route_shortest_path(event, ip_pkt)

#     def _handle_arp(self, event, packet):
#         arp_req = packet.next
#         if arp_req.opcode == arp.REQUEST:
#             dst_ip = str(arp_req.protodst)
#             try:
#                 host_id = int(dst_ip.split('.')[-1])
#                 mac_reply = "00:00:00:00:00:%02d" % host_id
#                 reply = arp()
#                 reply.opcode = arp.REPLY
#                 reply.hwdst = arp_req.hwsrc
#                 reply.protodst = arp_req.protosrc
#                 reply.hwsrc = EthAddr(mac_reply)
#                 reply.protosrc = arp_req.protodst
#                 ether = ethernet()
#                 ether.type = ethernet.ARP_TYPE
#                 ether.src = EthAddr(mac_reply)
#                 ether.dst = packet.src
#                 ether.payload = reply
#                 msg = of.ofp_packet_out()
#                 msg.data = ether.pack()
#                 msg.actions.append(of.ofp_action_output(port=event.port))
#                 event.connection.send(msg)
#             except: pass

#     def _route_shortest_path(self, event, ip_pkt):
#         dpid = event.dpid
#         try:
#             dst_id = int(str(ip_pkt.dstip).split('.')[-1])
#             target = self.host_map.get(dst_id)
#             if target:
#                 path = self._get_shortest_path(dpid, target['sw'])
#                 if dpid == target['sw']: out_port = target['port']
#                 elif len(path) > 1: out_port = self.adjacency[dpid][path[1]]
#                 else: return
#                 msg = of.ofp_packet_out()
#                 msg.data = event.ofp
#                 msg.actions.append(of.ofp_action_output(port=out_port))
#                 event.connection.send(msg)
#         except: pass

#     def _forward_te_packet(self, event, path):
#         dpid = event.dpid
#         if dpid in path:
#             idx = path.index(dpid)
#             if idx == len(path)-1: out_port = 1
#             else: out_port = self.adjacency[dpid][path[idx+1]]
#             msg = of.ofp_packet_out()
#             msg.data = event.ofp
#             msg.actions.append(of.ofp_action_output(port=out_port))
#             event.connection.send(msg)

# def launch():
#     core.registerNew(CongestionController)
#     core.openflow.addListenerByName("ConnectionUp", core.CongestionController._handle_ConnectionUp)
#     core.openflow.addListenerByName("PacketIn", core.CongestionController._handle_PacketIn)
#     core.openflow.addListenerByName("PortStatsReceived", core.CongestionController._handle_PortStatsReceived)







# *******************************************************************************************************************
# |                                                                                                                 |
# |                                               PERFECT                                                           |
# |                                                                                                                 |
# *******************************************************************************************************************


# #!/usr/bin/env python
# """
# Smart SDN Controller - Automatic Load Balancing
# - Cycles paths 3 times to find a clear route.
# - If congestion persists, enables "Smart Splitting".
# - Automatically distributes parallel flows (iperf -P 2) across paths.
# """

# import sys
# import time
# import threading
# from collections import defaultdict, deque

# from pox.core import core
# import pox.openflow.libopenflow_01 as of
# from pox.lib.addresses import IPAddr, EthAddr
# from pox.lib.packet.ethernet import ethernet
# from pox.lib.packet.arp import arp
# from pox.lib.packet.ipv4 import ipv4
# from pox.lib.packet.udp import udp
# from pox.lib.packet.tcp import tcp

# log = core.getLogger()

# class SmartController:
#     def __init__(self):
#         log.info("="*60)
#         log.info("SMART CONTROLLER: Automatic Load Balancing")
#         log.info("="*60)
        
#         self.switches = {}
#         self.port_stats = {}
#         self.mac_to_port = {} 
        
#         # --- TOPOLOGY ---
#         self.adjacency = {
#             1: {2:2, 4:3}, 2: {1:2, 3:3, 5:4}, 3: {2:2, 6:3},
#             4: {5:2, 1:3, 6:4}, 5: {4:2, 6:3, 2:4}, 6: {5:2, 3:3, 4:4}
#         }
#         self.host_map = {
#             1: {'sw': 1, 'port': 1}, 2: {'sw': 4, 'port': 1},
#             3: {'sw': 2, 'port': 1}, 4: {'sw': 5, 'port': 1},
#             5: {'sw': 3, 'port': 1}, 6: {'sw': 6, 'port': 1}
#         }
        
#         # --- SETTINGS ---
#         self.THRESHOLD = 0.70
#         self.MONITOR_INTERVAL = 2
#         self.PERSISTENCE = 2
#         self.congestion_count = defaultdict(int)
        
#         # --- PATH DEFINITIONS ---
#         self.te_paths = {
#             1: {'name': 'Primary (S1-S2-S3)', 'route': [1, 2, 3, 6]},
#             2: {'name': 'Alt 1 (S1-S4-S5)',   'route': [1, 4, 5, 6]},
#             3: {'name': 'Alt 2 (S1-S4-S6)',   'route': [1, 4, 6]}
#         }
#         self.current_path_id = 1
        
#         # --- SMART LOGIC STATE ---
#         self.reroute_attempts = 0
#         self.load_balancing_mode = False

#         # Start Monitoring
#         t = threading.Thread(target=self._monitor_network)
#         t.daemon = True
#         t.start()

#     def _get_shortest_path(self, src, dst):
#         """BFS for normal Pings"""
#         if src == dst: return []
#         queue = deque([(src, [src])])
#         visited = set([src])
#         while queue:
#             (node, path) = queue.popleft()
#             if node == dst: return path
#             if node in self.adjacency:
#                 for neighbor in self.adjacency[node]:
#                     if neighbor not in visited:
#                         visited.add(neighbor)
#                         queue.append((neighbor, path + [neighbor]))
#         return []

#     def _handle_ConnectionUp(self, event):
#         self.switches[event.dpid] = event.connection

#     def _monitor_network(self):
#         time.sleep(3)
#         while True:
#             try:
#                 for conn in self.switches.values():
#                     conn.send(of.ofp_stats_request(body=of.ofp_port_stats_request()))
#                 time.sleep(self.MONITOR_INTERVAL)
#             except: pass

#     def _handle_PortStatsReceived(self, event):
#         # Do not monitor if we are already in "Smart Mode" (Load Balancing)
#         # Because we expect high utilization on all links now.
#         if self.load_balancing_mode: return

#         curr_time = time.time()
#         for stat in event.stats:
#             if stat.port_no > of.OFPP_MAX: continue
#             key = (event.dpid, stat.port_no)
#             total_bytes = stat.tx_bytes + stat.rx_bytes
            
#             if key in self.port_stats:
#                 last_bytes, last_time = self.port_stats[key]
#                 time_diff = curr_time - last_time
#                 if time_diff > 0:
#                     util = ((total_bytes - last_bytes) * 8) / time_diff / 1000000000.0
                    
#                     if util > self.THRESHOLD:
#                         self.congestion_count[key] += 1
#                         if self.congestion_count[key] >= self.PERSISTENCE:
#                             log.warning("Congestion detected on s%d-p%d: %.1f%%", 
#                                        event.dpid, stat.port_no, util*100)
#                             self._trigger_reroute()
#                     else:
#                         self.congestion_count[key] = 0
#             self.port_stats[key] = (total_bytes, curr_time)

#     def _trigger_reroute(self):
#         self.reroute_attempts += 1
#         log.info("Congestion Event #%d detected.", self.reroute_attempts)
        
#         if self.reroute_attempts <= 3:
#             # Phase 1: Try shifting the whole flow
#             self.current_path_id = (self.current_path_id % 3) + 1
#             new_path = self.te_paths[self.current_path_id]
#             log.info(">>> Attempting Reroute to %s", new_path['name'])
            
#             # Install new path for "General" H1->H6 traffic
#             self._install_path('10.0.0.1', '10.0.0.6', new_path['route'])
#             self.congestion_count.clear()
            
#         else:
#             # Phase 2: Give up shifting, start Splitting
#             if not self.load_balancing_mode:
#                 log.info("!!!" + "="*40 + "!!!")
#                 log.info("MAX ATTEMPTS. ACTIVATING SMART LOAD BALANCING.")
#                 log.info("New flows will be split across Primary and Alt 1.")
#                 log.info("!!!" + "="*40 + "!!!")
#                 self.load_balancing_mode = True
                
#                 # Delete existing "Whole Flow" rules so we can split micro-flows
#                 self._remove_all_flows('10.0.0.1', '10.0.0.6')

#     def _handle_PacketIn(self, event):
#         packet = event.parsed
#         if not packet.parsed: return
        
#         # ARP Proxy (Required for Connectivity)
#         if isinstance(packet.next, arp):
#             self._handle_arp(event, packet)
#             return

#         if isinstance(packet.next, ipv4):
#             ip = packet.next
#             src, dst = str(ip.srcip), str(ip.dstip)
            
#             # === H1 -> H6 TRAFFIC HANDLING ===
#             if src == '10.0.0.1' and dst == '10.0.0.6':
                
#                 if self.load_balancing_mode:
#                     # SMART SPLIT LOGIC
#                     # Check Source Port (UDP/TCP) to identify the "stream"
#                     pkt_layer = ip.next
#                     src_port = 0
#                     if isinstance(pkt_layer, udp) or isinstance(pkt_layer, tcp):
#                         src_port = pkt_layer.srcport
                    
#                     # Logic: Even Ports -> Path 1, Odd Ports -> Path 2
#                     if src_port % 2 == 0:
#                         path = self.te_paths[1]['route'] # Primary
#                         path_name = "Primary"
#                     else:
#                         path = self.te_paths[2]['route'] # Alt 1
#                         path_name = "Alt 1"
                    
#                     # Install Rule for THIS specific stream only
#                     #log.debug("SmartLB: Routing Stream (Port %d) to %s", src_port, path_name)                # &&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&
#                     self._install_microflow(ip, pkt_layer, path)
                    
#                     # Forward this packet
#                     self._forward_packet(event, path)
                    
#                 else:
#                     # NORMAL MODE: Route everything to current path
#                     path = self.te_paths[self.current_path_id]['route']
#                     self._install_path(src, dst, path)
#                     self._forward_packet(event, path)
#                 return

#             # === ALL OTHER TRAFFIC (Pings, etc) ===
#             self._route_shortest_path(event, ip)

#     def _install_path(self, src, dst, path):
#         """Installs generic rule for IP pair"""
#         match = of.ofp_match()
#         match.dl_type = 0x800
#         match.nw_src = IPAddr(src)
#         match.nw_dst = IPAddr(dst)
#         self._send_flow_mod(match, path)

#     def _install_microflow(self, ip_pkt, transport_pkt, path):
#         """Installs specific rule for one connection (IP + Port)"""
#         match = of.ofp_match()
#         match.dl_type = 0x800
#         match.nw_src = ip_pkt.srcip
#         match.nw_dst = ip_pkt.dstip
#         match.nw_proto = ip_pkt.protocol
        
#         if isinstance(transport_pkt, udp) or isinstance(transport_pkt, tcp):
#              match.tp_src = transport_pkt.srcport
#              match.tp_dst = transport_pkt.dstport
        
#         # High priority to override any generic rules
#         self._send_flow_mod(match, path, priority=200)

#     def _send_flow_mod(self, match, path, priority=100):
#         for i, curr_sw in enumerate(path):
#             if curr_sw not in self.switches: continue
            
#             if i == len(path) - 1: out_port = 1
#             else: out_port = self.adjacency[curr_sw][path[i+1]]
            
#             msg = of.ofp_flow_mod()
#             msg.match = match
#             msg.priority = priority
#             msg.actions.append(of.ofp_action_output(port=out_port))
#             self.switches[curr_sw].send(msg)

#     def _forward_packet(self, event, path):
#         dpid = event.dpid
#         if dpid in path:
#             idx = path.index(dpid)
#             if idx == len(path)-1: out_port = 1
#             else: out_port = self.adjacency[dpid][path[idx+1]]
            
#             msg = of.ofp_packet_out()
#             msg.data = event.ofp
#             msg.actions.append(of.ofp_action_output(port=out_port))
#             event.connection.send(msg)

#     def _remove_all_flows(self, src, dst):
#         """Clears old rules to allow new splitting logic to take over"""
#         match = of.ofp_match()
#         match.dl_type = 0x800
#         match.nw_src = IPAddr(src)
#         match.nw_dst = IPAddr(dst)
#         msg = of.ofp_flow_mod(command=of.OFPFC_DELETE)
#         msg.match = match
#         for conn in self.switches.values():
#             conn.send(msg)

#     def _handle_arp(self, event, packet):
#         # (Standard ARP Proxy Code - Same as before)
#         arp_req = packet.next
#         if arp_req.opcode == arp.REQUEST:
#             dst_ip = str(arp_req.protodst)
#             try:
#                 host_id = int(dst_ip.split('.')[-1])
#                 mac_reply = "00:00:00:00:00:%02d" % host_id
#                 reply = arp()
#                 reply.opcode = arp.REPLY
#                 reply.hwdst = arp_req.hwsrc
#                 reply.protodst = arp_req.protosrc
#                 reply.hwsrc = EthAddr(mac_reply)
#                 reply.protosrc = arp_req.protodst
#                 ether = ethernet()
#                 ether.type = ethernet.ARP_TYPE
#                 ether.src = EthAddr(mac_reply)
#                 ether.dst = packet.src
#                 ether.payload = reply
#                 msg = of.ofp_packet_out()
#                 msg.data = ether.pack()
#                 msg.actions.append(of.ofp_action_output(port=event.port))
#                 event.connection.send(msg)
#             except: pass

#     def _route_shortest_path(self, event, ip_pkt):
#         # (Standard Shortest Path Code - Same as before)
#         dpid = event.dpid
#         try:
#             dst_id = int(str(ip_pkt.dstip).split('.')[-1])
#             target = self.host_map.get(dst_id)
#             if target:
#                 path = self._get_shortest_path(dpid, target['sw'])
#                 if dpid == target['sw']: out_port = target['port']
#                 elif len(path) > 1: out_port = self.adjacency[dpid][path[1]]
#                 else: return
#                 msg = of.ofp_packet_out()
#                 msg.data = event.ofp
#                 msg.actions.append(of.ofp_action_output(port=out_port))
#                 event.connection.send(msg)
#         except: pass

# def launch():
#     core.registerNew(SmartController)
#     core.openflow.addListenerByName("ConnectionUp", core.SmartController._handle_ConnectionUp)
#     core.openflow.addListenerByName("PacketIn", core.SmartController._handle_PacketIn)
#     core.openflow.addListenerByName("PortStatsReceived", core.SmartController._handle_PortStatsReceived)



#*************************************-------------------------------------***********************************************



# #!/usr/bin/env python
# """
# Smart SDN Controller - Hybrid Mode
# - Normal Operation: Cycles paths to find a clear route.
# - Adaptive Logic: Raises threshold on Alt 2 to stabilize traffic.
# - Failsafe: If even Alt 2 is overwhelmed (>95%), triggers Smart Load Balancing.
# """

# import sys
# import time
# import threading
# from collections import defaultdict, deque

# from pox.core import core
# import pox.openflow.libopenflow_01 as of
# from pox.lib.addresses import IPAddr, EthAddr
# from pox.lib.packet.ethernet import ethernet
# from pox.lib.packet.arp import arp
# from pox.lib.packet.ipv4 import ipv4
# from pox.lib.packet.udp import udp
# from pox.lib.packet.tcp import tcp

# log = core.getLogger()

# class SmartController:
#     def __init__(self):
#         log.info("="*60)
#         log.info("SMART CONTROLLER: Adaptive Threshold + Load Balancing")
#         log.info("="*60)
        
#         self.switches = {}
#         self.port_stats = {}
#         self.mac_to_port = {} 
        
#         # --- TOPOLOGY ---
#         self.adjacency = {
#             1: {2:2, 4:3}, 2: {1:2, 3:3, 5:4}, 3: {2:2, 6:3},
#             4: {5:2, 1:3, 6:4}, 5: {4:2, 6:3, 2:4}, 6: {5:2, 3:3, 4:4}
#         }
#         self.host_map = {
#             1: {'sw': 1, 'port': 1}, 2: {'sw': 4, 'port': 1},
#             3: {'sw': 2, 'port': 1}, 4: {'sw': 5, 'port': 1},
#             5: {'sw': 3, 'port': 1}, 6: {'sw': 6, 'port': 1}
#         }
        
#         # --- SETTINGS ---
#         self.THRESHOLD_NORMAL = 0.70  # Standard 70% limit
#         self.THRESHOLD_HIGH = 0.98    # Higher 95% limit for Alt 2
#         self.MONITOR_INTERVAL = 2
#         self.PERSISTENCE = 2
#         self.congestion_count = defaultdict(int)
        
#         # --- PATH DEFINITIONS ---
#         self.te_paths = {
#             1: {'name': 'Primary (S1-S2-S3)', 'route': [1, 2, 3, 6]},
#             2: {'name': 'Alt 1 (S1-S4-S5)',   'route': [1, 4, 5, 6]},
#             3: {'name': 'Alt 2 (S1-S4-S6)',   'route': [1, 4, 6]}
#         }
#         self.current_path_id = 1
        
#         # --- SMART LOGIC STATE ---
#         self.reroute_attempts = 0
#         self.load_balancing_mode = False

#         # Start Monitoring
#         t = threading.Thread(target=self._monitor_network)
#         t.daemon = True
#         t.start()

#     def _get_shortest_path(self, src, dst):
#         """BFS for normal Pings"""
#         if src == dst: return []
#         queue = deque([(src, [src])])
#         visited = set([src])
#         while queue:
#             (node, path) = queue.popleft()
#             if node == dst: return path
#             if node in self.adjacency:
#                 for neighbor in self.adjacency[node]:
#                     if neighbor not in visited:
#                         visited.add(neighbor)
#                         queue.append((neighbor, path + [neighbor]))
#         return []

#     def _handle_ConnectionUp(self, event):
#         self.switches[event.dpid] = event.connection

#     def _monitor_network(self):
#         time.sleep(3)
#         while True:
#             try:
#                 for conn in self.switches.values():
#                     conn.send(of.ofp_stats_request(body=of.ofp_port_stats_request()))
#                 time.sleep(self.MONITOR_INTERVAL)
#             except: pass

#     def _handle_PortStatsReceived(self, event):
#         if self.load_balancing_mode: return

#         curr_time = time.time()
#         for stat in event.stats:
#             if stat.port_no > of.OFPP_MAX: continue
#             key = (event.dpid, stat.port_no)
#             total_bytes = stat.tx_bytes + stat.rx_bytes
            
#             if key in self.port_stats:
#                 last_bytes, last_time = self.port_stats[key]
#                 time_diff = curr_time - last_time
#                 if time_diff > 0:
#                     util = ((total_bytes - last_bytes) * 8) / time_diff / 1000000000.0
                    
#                     # === ADAPTIVE THRESHOLD LOGIC ===
#                     # If we are on Alt 2 (Path 3), use Higher Threshold (0.95)
#                     # Otherwise, use Normal Threshold (0.70)
#                     current_limit = self.THRESHOLD_NORMAL
#                     if self.current_path_id == 3:
#                         current_limit = self.THRESHOLD_HIGH
                    
#                     if util > current_limit:
#                         self.congestion_count[key] += 1
#                         if self.congestion_count[key] >= self.PERSISTENCE:
#                             log.warning("Congestion s%d-p%d: %.1f%% (Limit: %.0f%%)", 
#                                        event.dpid, stat.port_no, util*100, current_limit*100)
#                             self._trigger_reroute()
#                     else:
#                         self.congestion_count[key] = 0
#             self.port_stats[key] = (total_bytes, curr_time)

#     def _trigger_reroute(self):
#         self.reroute_attempts += 1
#         log.info("Congestion Event #%d detected.", self.reroute_attempts)
        
#         if self.reroute_attempts <= 3:
#             # Phase 1: Try shifting the whole flow
#             self.current_path_id = (self.current_path_id % 3) + 1
#             new_path = self.te_paths[self.current_path_id]
#             log.info(">>> Attempting Reroute to %s", new_path['name'])
            
#             # Install new path for "General" H1->H6 traffic
#             self._install_path('10.0.0.1', '10.0.0.6', new_path['route'])
#             self.congestion_count.clear()
            
#         else:
#             # Phase 2: Give up shifting, start Splitting
#             if not self.load_balancing_mode:
#                 log.info("!!!" + "="*40 + "!!!")
#                 log.info("MAX ATTEMPTS (Even Alt 2 Failed). ACTIVATING LOAD BALANCING.")
#                 log.info("!!!" + "="*40 + "!!!")
#                 self.load_balancing_mode = True
#                 self._remove_all_flows('10.0.0.1', '10.0.0.6')

#     def _handle_PacketIn(self, event):
#         packet = event.parsed
#         if not packet.parsed: return
        
#         if isinstance(packet.next, arp):
#             self._handle_arp(event, packet)
#             return

#         if isinstance(packet.next, ipv4):
#             ip = packet.next
#             src, dst = str(ip.srcip), str(ip.dstip)
            
#             # === H1 -> H6 TRAFFIC HANDLING ===
#             if src == '10.0.0.1' and dst == '10.0.0.6':
                
#                 if self.load_balancing_mode:
#                     # SMART SPLIT LOGIC
#                     pkt_layer = ip.next
#                     src_port = 0
#                     if isinstance(pkt_layer, udp) or isinstance(pkt_layer, tcp):
#                         src_port = pkt_layer.srcport
                    
#                     # Logic: Even Ports -> Path 1, Odd Ports -> Path 2
#                     if src_port % 2 == 0:
#                         path = self.te_paths[1]['route'] # Primary
#                     else:
#                         path = self.te_paths[2]['route'] # Alt 1
                    
#                     # log.debug("SmartLB: Routing Stream (Port %d)", src_port)
#                     self._install_microflow(ip, pkt_layer, path)
#                     self._forward_packet(event, path)
                    
#                 else:
#                     # NORMAL MODE
#                     path = self.te_paths[self.current_path_id]['route']
#                     self._install_path(src, dst, path)
#                     self._forward_packet(event, path)
#                 return

#             # === ALL OTHER TRAFFIC ===
#             self._route_shortest_path(event, ip)

#     def _install_path(self, src, dst, path):
#         match = of.ofp_match()
#         match.dl_type = 0x800
#         match.nw_src = IPAddr(src)
#         match.nw_dst = IPAddr(dst)
#         self._send_flow_mod(match, path)

#     def _install_microflow(self, ip_pkt, transport_pkt, path):
#         match = of.ofp_match()
#         match.dl_type = 0x800
#         match.nw_src = ip_pkt.srcip
#         match.nw_dst = ip_pkt.dstip
#         match.nw_proto = ip_pkt.protocol
#         if isinstance(transport_pkt, udp) or isinstance(transport_pkt, tcp):
#              match.tp_src = transport_pkt.srcport
#              match.tp_dst = transport_pkt.dstport
#         self._send_flow_mod(match, path, priority=200)

#     def _send_flow_mod(self, match, path, priority=100):
#         for i, curr_sw in enumerate(path):
#             if curr_sw not in self.switches: continue
#             if i == len(path) - 1: out_port = 1
#             else: out_port = self.adjacency[curr_sw][path[i+1]]
#             msg = of.ofp_flow_mod()
#             msg.match = match
#             msg.priority = priority
#             msg.actions.append(of.ofp_action_output(port=out_port))
#             self.switches[curr_sw].send(msg)

#     def _forward_packet(self, event, path):
#         dpid = event.dpid
#         if dpid in path:
#             idx = path.index(dpid)
#             if idx == len(path)-1: out_port = 1
#             else: out_port = self.adjacency[dpid][path[idx+1]]
#             msg = of.ofp_packet_out()
#             msg.data = event.ofp
#             msg.actions.append(of.ofp_action_output(port=out_port))
#             event.connection.send(msg)

#     def _remove_all_flows(self, src, dst):
#         match = of.ofp_match()
#         match.dl_type = 0x800
#         match.nw_src = IPAddr(src)
#         match.nw_dst = IPAddr(dst)
#         msg = of.ofp_flow_mod(command=of.OFPFC_DELETE)
#         msg.match = match
#         for conn in self.switches.values():
#             conn.send(msg)

#     def _handle_arp(self, event, packet):
#         arp_req = packet.next
#         if arp_req.opcode == arp.REQUEST:
#             dst_ip = str(arp_req.protodst)
#             try:
#                 host_id = int(dst_ip.split('.')[-1])
#                 mac_reply = "00:00:00:00:00:%02d" % host_id
#                 reply = arp()
#                 reply.opcode = arp.REPLY
#                 reply.hwdst = arp_req.hwsrc
#                 reply.protodst = arp_req.protosrc
#                 reply.hwsrc = EthAddr(mac_reply)
#                 reply.protosrc = arp_req.protodst
#                 ether = ethernet()
#                 ether.type = ethernet.ARP_TYPE
#                 ether.src = EthAddr(mac_reply)
#                 ether.dst = packet.src
#                 ether.payload = reply
#                 msg = of.ofp_packet_out()
#                 msg.data = ether.pack()
#                 msg.actions.append(of.ofp_action_output(port=event.port))
#                 event.connection.send(msg)
#             except: pass

#     def _route_shortest_path(self, event, ip_pkt):
#         dpid = event.dpid
#         try:
#             dst_id = int(str(ip_pkt.dstip).split('.')[-1])
#             target = self.host_map.get(dst_id)
#             if target:
#                 path = self._get_shortest_path(dpid, target['sw'])
#                 if dpid == target['sw']: out_port = target['port']
#                 elif len(path) > 1: out_port = self.adjacency[dpid][path[1]]
#                 else: return
#                 msg = of.ofp_packet_out()
#                 msg.data = event.ofp
#                 msg.actions.append(of.ofp_action_output(port=out_port))
#                 event.connection.send(msg)
#         except: pass

# def launch():
#     core.registerNew(SmartController)
#     core.openflow.addListenerByName("ConnectionUp", core.SmartController._handle_ConnectionUp)
#     core.openflow.addListenerByName("PacketIn", core.SmartController._handle_PacketIn)
#     core.openflow.addListenerByName("PortStatsReceived", core.SmartController._handle_PortStatsReceived)





#---------------------------------------------------Was Great ___________________________________________________________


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