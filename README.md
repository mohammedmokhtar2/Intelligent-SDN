# Intelligent SDN Congestion Control & Load Balancing 🚀

This project implements an **Adaptive Traffic Engineering Controller** using **POX** and **Mininet**. It provides real-time congestion detection, proactive flow rerouting, and failsafe multi-path load balancing to maximize throughput and minimize packet loss in Software-Defined Networks (SDN).

---

## 📌 Project Overview

Traditional networks rely on static routing, which often results in congested links while alternative paths remain underutilized. This SDN-based solution overcomes these limitations by:

1. **Monitoring** link utilization in real time
2. **Rerouting** elephant flows (large data transfers) to redundant paths
3. **Stabilizing** routes using adaptive thresholds to prevent oscillation
4. **Load balancing** traffic across multiple paths when single-link capacity is exceeded

---

## 🛠️ Technologies Used

- **Controller:** POX (Python 2.7)
- **Network Emulator:** Mininet (Open vSwitch)
- **SDN Protocol:** OpenFlow 1.0
- **Testing Tools:** Iperf, Ping

---

## 📊 Features & Algorithms

### Phase 1: Baseline Routing
- ARP proxy implementation
- Dijkstra’s shortest path algorithm for basic connectivity

### Phase 2: Congestion Detection
- Periodic polling of switch statistics every 2 seconds
- Congestion detected when link utilization exceeds **70%**

### Phase 3 & 4: Rerouting & Stability
- Automatic flow migration to **Alternate Path 1** or **Alternate Path 2**
- **Adaptive Thresholding:** Increases the alarm threshold to **98%** for optimized paths, allowing heavy flows without route flapping

### Phase 5: Smart Load Balancing
- **Failsafe mode** activated when traffic exceeds 98% of link capacity
- **Micro-flow splitting** based on L4 (TCP/UDP) ports
- Parallel traffic distribution across multiple paths
- **Achieved Result:** **2.01 Gbps** aggregated throughput over 1 Gbps links

---

## ⚙️ Setup & Installation

### Prerequisites
- Ubuntu 20.04 (or similar Linux distribution)
- Python 2.7
- Mininet
- POX Controller

---

## 🚀 Running the Project

### 1️⃣ Clone the Repository
```bash
git clone https://github.com/your-username/SDN-Congestion-Control.git
cd SDN-Congestion-Control
```

### 2️⃣ Start the Controller
Run the controller with INFO logging to observe each operational phase:
```bash
PYTHONPATH=. ./venv/bin/python ~/pox/pox.py log.level --INFO src.controller
```

### 3️⃣ Launch the Network Topology
In a separate terminal, start the custom 6-switch mesh topology:
```bash
sudo PYTHONPATH=. ./venv/bin/python src/topology.py
```

---

## 🧪 Testing Scenarios

### Test 1: Congestion Detection & Rerouting (Phase 4)
Simulate an 850 Mbps flow and observe automatic rerouting and stabilization.

```bash
# In Mininet CLI
mininet> h6 iperf -s -u &
mininet> h1 iperf -c 10.0.0.6 -u -b 850M -t 30
```

✅ **Expected Result:** ~891 Mbps throughput with ~0% packet loss

---

### Test 2: Extreme Load Balancing (Phase 5)
Simulate link overload and verify traffic splitting across multiple paths.

```bash
# Trigger failsafe mode
mininet> h1 iperf -c 10.0.0.6 -u -b 960M -t 40

# After "ACTIVATING LOAD BALANCING" appears in logs
mininet> h1 iperf -c 10.0.0.6 -u -b 960M -P 2 -t 15
```

✅ **Expected Result:** **[SUM] ~2.01 Gbits/sec** aggregated bandwidth

---

## 📸 Screenshots (Optional)

You can add screenshots under an `images/` directory and reference them here:

- Baseline: 0% packet loss on `pingall`
- Optimized Routing: Zero packet loss at 850 Mbps
- Load Balancing: 2.01 Gbps aggregated throughput

---


## 📄 Developer

**Eng.Mohammed Mokhtar**.

## 📄 License

This project is licensed under the **MIT License**.



