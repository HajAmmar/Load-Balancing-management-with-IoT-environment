import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl
import random
import matplotlib.pyplot as plt

# ======================================================
#  STEP 1: DEFINE FUZZY LOGIC INPUTS AND OUTPUTS
# ======================================================

# Input variables (task characteristics)
task_length = ctrl.Antecedent(np.arange(0, 101, 1), 'task_length')
processing_time = ctrl.Antecedent(np.arange(0, 31, 1), 'processing_time')
user_delay = ctrl.Antecedent(np.arange(0, 11, 1), 'user_delay')

# Output variable (priority)
priority = ctrl.Consequent(np.arange(0, 101, 1), 'priority')

# Define membership functions for each fuzzy variable
task_length['short'] = fuzz.trimf(task_length.universe, [0, 0, 40])
task_length['medium'] = fuzz.trimf(task_length.universe, [30, 50, 70])
task_length['long'] = fuzz.trimf(task_length.universe, [60, 100, 100])

processing_time['short'] = fuzz.trimf(processing_time.universe, [0, 0, 10])
processing_time['medium'] = fuzz.trimf(processing_time.universe, [5, 15, 25])
processing_time['long'] = fuzz.trimf(processing_time.universe, [20, 30, 30])

user_delay['low'] = fuzz.trimf(user_delay.universe, [0, 0, 4])
user_delay['medium'] = fuzz.trimf(user_delay.universe, [3, 5, 8])
user_delay['high'] = fuzz.trimf(user_delay.universe, [6, 10, 10])

priority['low'] = fuzz.trimf(priority.universe, [0, 0, 40])
priority['medium'] = fuzz.trimf(priority.universe, [30, 50, 70])
priority['high'] = fuzz.trimf(priority.universe, [60, 100, 100])

# Define fuzzy rules for priority determination
rules = [
    ctrl.Rule(task_length['short'] & processing_time['short'] & user_delay['low'], priority['high']),
    ctrl.Rule(task_length['medium'] & processing_time['medium'] & user_delay['medium'], priority['medium']),
    ctrl.Rule(task_length['long'] & processing_time['long'] & user_delay['high'], priority['low']),
    ctrl.Rule(user_delay['high'] & processing_time['short'], priority['medium']),
    ctrl.Rule(task_length['short'] & user_delay['high'], priority['medium'])
]

# Build the fuzzy control system
priority_ctrl = ctrl.ControlSystem(rules)

# ======================================================
#  STEP 2: INITIALIZE EDGE DEVICES
# ======================================================

# Simulate multiple edge devices with random starting conditions
edge_devices = {
    f"Device_{i}": {
        "capacity": random.randint(5, 10),  # Max tasks the device can handle
        "load": 0,  # Current number of tasks
        "chaotic_weight": random.uniform(0.2, 0.8),  # Initial chaos factor
        "latency": random.uniform(5, 20),  # ms
        "packet_loss": random.uniform(0.01, 0.05),  # Probability (1–5%)
        "overhead": random.uniform(0.05, 0.15),  # Processing overhead (fraction)
        "throughput": random.uniform(2, 5),  # Mbps
        "tasks": []  # Task IDs assigned
    }
    for i in range(1, 6)  # 5 edge devices
}


# ======================================================
#  STEP 3: FUZZY AND CHAOTIC FUNCTIONS
# ======================================================

def get_priority(task_len, proc_time, delay):
    """Compute fuzzy priority score for a given task."""
    try:
        sim = ctrl.ControlSystemSimulation(priority_ctrl)
        sim.input['task_length'] = task_len
        sim.input['processing_time'] = proc_time
        sim.input['user_delay'] = delay
        sim.compute()
        return sim.output.get('priority', 50)
    except Exception:
        return 50


def update_chaotic_weights():
    """Apply chaotic update using the logistic map."""
    r = 3.99  # Chaotic constant (close to chaos region)
    for dev in edge_devices.values():
        x = dev['chaotic_weight']
        dev['chaotic_weight'] = r * x * (1 - x)


def update_network_parameters():
    """Randomly fluctuate network metrics to simulate real-time conditions."""
    for dev in edge_devices.values():
        dev['latency'] = max(1, dev['latency'] + random.uniform(-0.5, 0.5))
        dev['packet_loss'] = max(0, min(0.2, dev['packet_loss'] + random.uniform(-0.005, 0.005)))
        dev['overhead'] = max(0.05, min(0.3, dev['overhead'] + random.uniform(-0.01, 0.01)))
        dev['throughput'] = max(1, min(10, dev['throughput'] + random.uniform(-0.2, 0.2)))


def device_score(dev):
    """Compute composite score: lower is better."""
    load_ratio = dev['load'] / dev['capacity']
    return (load_ratio * dev['chaotic_weight']) + (dev['latency'] / 100) + \
           dev['packet_loss'] + dev['overhead'] - (dev['throughput'] / 50)


# ======================================================
#  STEP 4: TASK ASSIGNMENT PROCESS
# ======================================================

def assign_task(task_id, task_len, proc_time, delay):
    """Assign task to the best edge device."""
    update_chaotic_weights()
    update_network_parameters()
    priority_score = get_priority(task_len, proc_time, delay)

    # Evaluate all devices and pick one with the lowest composite score
    best_device = min(edge_devices.keys(), key=lambda d: device_score(edge_devices[d]))

    edge_devices[best_device]['tasks'].append(task_id)
    edge_devices[best_device]['load'] += 1

    print(f"Task {task_id:02d}: Priority={priority_score:.1f} → {best_device} "
          f"[Lat={edge_devices[best_device]['latency']:.1f}ms, "
          f"PL={edge_devices[best_device]['packet_loss'] * 100:.1f}%, "
          f"OH={edge_devices[best_device]['overhead']:.2f}, "
          f"Thr={edge_devices[best_device]['throughput']:.2f}Mbps]")

    return {dev: info['load'] for dev, info in edge_devices.items()}


# ======================================================
#  STEP 5: SIMULATION & REAL-TIME VISUALIZATION
# ======================================================

num_tasks = 40
loads_history = {dev: [] for dev in edge_devices}
avg_latency, avg_throughput, avg_packet_loss, avg_overhead = [], [], [], []
task_ids = []

plt.ion()
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8))
fig.suptitle("IoT Edge Load Balancing (Fuzzy + Chaotic System)")

for task_id in range(1, num_tasks + 1):
    # Randomly generate a new IoT task
    tlen = random.randint(10, 100)
    proc = random.randint(1, 30)
    delay = random.randint(0, 10)

    # Assign it using our smart fuzzy-chaotic method
    loads = assign_task(task_id, tlen, proc, delay)

    # Collect metrics
    for dev in edge_devices:
        loads_history[dev].append(loads[dev])

    avg_latency.append(np.mean([d['latency'] for d in edge_devices.values()]))
    avg_throughput.append(np.mean([d['throughput'] for d in edge_devices.values()]))
    avg_packet_loss.append(np.mean([d['packet_loss'] * 100 for d in edge_devices.values()]))  # %
    avg_overhead.append(np.mean([d['overhead'] * 100 for d in edge_devices.values()]))  # %
    task_ids.append(task_id)

    # --- Plot Load per Device ---
    ax1.clear()
    for dev, loads in loads_history.items():
        ax1.plot(task_ids, loads, label=dev)
    ax1.set_ylabel("Tasks per Device")
    ax1.legend(loc='upper left')
    ax1.set_ylim(0, max([d['capacity'] for d in edge_devices.values()]) + 2)

    # --- Plot Performance Metrics ---
    ax2.clear()
    ax2.plot(task_ids, avg_latency, '-r', label='Avg Latency (ms)')
    ax2.plot(task_ids, avg_throughput, '-g', label='Avg Throughput (Mbps)')
    ax2.plot(task_ids, avg_packet_loss, '-b', label='Avg Packet Loss (%)')
    ax2.plot(task_ids, avg_overhead, '-m', label='Avg Overhead (%)')
    ax2.set_xlabel("Task Number")
    ax2.set_ylabel("Performance Metrics")
    ax2.legend(loc='upper left')
    plt.pause(0.3)

plt.ioff()
plt.show()

# ======================================================
#  STEP 6: FINAL PERFORMANCE SUMMARY
# ======================================================
print("\n=== FINAL SUMMARY ===")
for name, info in edge_devices.items():
    util = (info['load'] / info['capacity']) * 100
    print(f"{name}: {info['load']} tasks ({util:.1f}% utilization) "
          f"→ Lat={info['latency']:.1f}ms | Thr={info['throughput']:.2f}Mbps | "
          f"PL={info['packet_loss'] * 100:.1f}% | OH={info['overhead'] * 100:.1f}% | Tasks={info['tasks']}")
