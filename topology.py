#!/usr/bin/env python
"""
SDN Congestion Management - Topology
Runs in Python 2.7 virtual environment
"""

import sys
import time
from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import RemoteController
from mininet.cli import CLI
from mininet.log import setLogLevel, info

class SDNTopology(Topo):
    """Custom topology with 6 switches and 6 hosts"""
    
    def __init__(self):
        Topo.__init__(self)
        
        print ("\n" + "="*60)
        print ("SDN CONGESTION MANAGEMENT PROJECT")
        print ("Python: " + sys.version.split()[0])
        print ("Virtual Environment: Active")
        print ("="*60)
        
        # # Create switches
        # switches = {}
        # for i in range(1, 7):
        #     switches[i] = self.addSwitch('s%d' % i)
        #     print ("Created Switch s%d" % i)
        
        # # Create hosts with IP addresses
        # hosts = {}
        # for i in range(1, 7):
        #     hosts[i] = self.addHost('h%d' % i,
        #                            ip='10.0.0.%d/24' % i,
        #                            mac='00:00:00:00:00:%02d' % i)
        #     print ("Created Host h%d with IP 10.0.0.%d" % (i, i))
        
        # # Connect hosts to switches
        # self.addLink(hosts[1], switches[1])  # H1-S1
        # self.addLink(hosts[2], switches[4])  # H2-S4
        # self.addLink(hosts[3], switches[2])  # H3-S2
        # self.addLink(hosts[4], switches[5])  # H4-S5
        # self.addLink(hosts[5], switches[3])  # H5-S3
        # self.addLink(hosts[6], switches[6])  # H6-S6
        
        # # Create network grid (all links 1 Gbps)
        # # Top row: S1 - S2 - S3
        # self.addLink(switches[1], switches[2], bw=1000)
        # self.addLink(switches[2], switches[3], bw=1000)
        
        # # Bottom row: S4 - S5 - S6
        # self.addLink(switches[4], switches[5], bw=1000)
        # self.addLink(switches[5], switches[6], bw=1000)
        
        # # Vertical connections
        # self.addLink(switches[1], switches[4], bw=1000)
        # self.addLink(switches[2], switches[5], bw=1000)
        # self.addLink(switches[3], switches[6], bw=1000)
         # Create switches
        switches = {}
        for i in range(1, 7):
            switches[i] = self.addSwitch('s%d' % i)
        
        # Create hosts
        hosts = {}
        for i in range(1, 7):
            hosts[i] = self.addHost('h%d' % i,
                                   ip='10.0.0.%d/24' % i,
                                   mac='00:00:00:00:00:%02d' % i)
        
        # Connect hosts to switches
        self.addLink(hosts[1], switches[1])
        self.addLink(hosts[2], switches[4])
        self.addLink(hosts[3], switches[2])
        self.addLink(hosts[4], switches[5])
        self.addLink(hosts[5], switches[3])
        self.addLink(hosts[6], switches[6])
        
        # Create network grid (all links 1 Gbps)
        # Top row
        self.addLink(switches[1], switches[2], bw=1000) # S1-S2
        self.addLink(switches[2], switches[3], bw=1000) # S2-S3
        
        # Bottom row
        self.addLink(switches[4], switches[5], bw=1000) # S4-S5
        self.addLink(switches[5], switches[6], bw=1000) # S5-S6
        
        # Vertical connections
        self.addLink(switches[1], switches[4], bw=1000) # S1-S4
        self.addLink(switches[2], switches[5], bw=1000) # S2-S5
        self.addLink(switches[3], switches[6], bw=1000) # S3-S6
        
        # === NEW LINK FOR ALTERNATE PATH 2 ===
        # Direct link from S4 to S6
        self.addLink(switches[4], switches[6], bw=1000)



        print ("\n" + "="*60)
        print ("TOPOLOGY CREATED:")
        print ("H1(10.0.0.1)---S1---S2---S3---H5(10.0.0.5)")
        print ("            |     |     |     |")
        print ("            |     |     |     |")
        print ("H2(10.0.0.2)---S4---S5---S6---H6(10.0.0.6)")
        print ("")
        print ("Elephant Flow: H1 -> H6 (850 Mbps)")
        print ("Congestion Point: S2-S3 link")
        print ("Alternative Paths: S1-S4-S5-S6, S1-S2-S5-S6")
        print ("="*60)

def run():
    """Run the topology"""
    setLogLevel('info')
    
    # Create topology
    topo = SDNTopology()
    
    # Create network with remote POX controller
    net = Mininet(topo=topo,
                  controller=lambda name: RemoteController(
                      name, ip='127.0.0.1', port=6633),
                  autoSetMacs=True,
                  autoStaticArp=True)
    
    print ("\nStarting network (connecting to POX controller)...")
    net.start()
    
    # Wait for controller connection
    time.sleep(5)
    
    print ("\nTesting connectivity...")
    net.pingAll()
    
    print ("\n" + "="*60)
    print ("NETWORK READY!")
    print ("="*60)
    print ("\nTo test congestion detection:")
    print ("1. Generate elephant flow:")
    print ("   mininet> h6 iperf -s -u &")
    print( "   mininet> h1 iperf -c 10.0.0.6 -u -b 850M -t 30 &")
    print ("\n2. Add cross traffic:")
    print ("   mininet> h3 iperf -s -u &")
    print ("   mininet> h2 iperf -c 10.0.0.3 -u -b 200M -t 20 &")
    print ("\n3. Monitor POX logs in another terminal:")
    print ("   tail -f ~/projects/SDN-Project/logs/pox.log")
    print ("\nType 'exit' to stop")
    print ("="*60)
    
    CLI(net)
    net.stop()
    print ("\nNetwork stopped.")

if __name__ == '__main__':
    run()

















# chmod +x scripts/setup.sh
# ./scripts/setup.sh



# chmod +x scripts/run.sh
# ./scripts/run.sh



# source venv/bin/activate
#sudo PYTHONPATH=/usr/lib/python2.7/dist-packages python topology.py
