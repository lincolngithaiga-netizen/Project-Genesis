"""
Configuration settings for IoT DoS Detection System
"""

# Network Configuration
HOST = 'localhost'
PORT = 5000
BUFFER_SIZE = 1024
MAX_CONNECTIONS = 100

# Detection Parameters
TIME_WINDOW = 60  # seconds
RATE_LIMIT = 100  # requests per time window
ALERT_COOLDOWN = 30  # seconds between repeated alerts

# Normal Device Simulation
NORMAL_DEVICES = 10
NORMAL_SEND_INTERVAL = (5, 15)  # min, max seconds between sends
NORMAL_JITTER = 2  # seconds of random variation

# Attack Simulation
ATTACK_THREADS = 50
ATTACK_INTERVAL = (0.01, 0.05)  # min, max seconds between attack packets
ATTACK_DURATION = 60  # seconds for sustained attack
ATTACK_BURST_MODE = True  # Enable burst attack pattern

# Logging
LOG_FILE = 'outputs/detection_log.csv'
ALERT_FILE = 'outputs/alerts.log'
STATS_INTERVAL = 10  # seconds between statistics reports

# Testing
TEST_SCENARIOS = ['normal', 'low_attack', 'high_attack', 'burst_attack', 'mixed']