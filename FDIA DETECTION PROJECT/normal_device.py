"""
Simulates legitimate IoT devices sending normal traffic
"""

import socket
import threading
import time
import random
import json
from datetime import datetime
from colorama import init, Fore, Style
import config

init(autoreset=True)

class IoTDevice:
    """Simulates a single IoT device"""
    
    def __init__(self, device_id, device_type):
        self.device_id = device_id
        self.device_type = device_type
        self.host = config.HOST
        self.port = config.PORT
        self.running = True
        
        # Device-specific data generation
        self.sensors = self.init_sensors()
        
    def init_sensors(self):
        """Initialize sensors based on device type"""
        sensors = {}
        
        if self.device_type == "temperature_sensor":
            sensors['temperature'] = 20.0  # Celsius
            sensors['humidity'] = 50.0     # Percentage
        elif self.device_type == "motion_sensor":
            sensors['motion'] = False
            sensors['activity_count'] = 0
        elif self.device_type == "pressure_sensor":
            sensors['pressure'] = 1013.25   # hPa
            sensors['altitude'] = 0         # meters
        else:  # generic sensor
            sensors['value'] = random.randint(0, 100)
            
        return sensors
    
    def generate_data(self):
        """Generate realistic sensor data"""
        timestamp = datetime.now().isoformat()
        
        if self.device_type == "temperature_sensor":
            # Simulate temperature variation
            self.sensors['temperature'] += random.uniform(-0.5, 0.5)
            self.sensors['temperature'] = max(-10, min(50, self.sensors['temperature']))
            self.sensors['humidity'] += random.uniform(-2, 2)
            self.sensors['humidity'] = max(0, min(100, self.sensors['humidity']))
            
            data = {
                'type': 'sensor_data',
                'device_id': self.device_id,
                'device_type': self.device_type,
                'timestamp': timestamp,
                'readings': {
                    'temperature': round(self.sensors['temperature'], 1),
                    'humidity': round(self.sensors['humidity'], 1),
                    'battery': random.randint(85, 100)
                }
            }
            
        elif self.device_type == "motion_sensor":
            # Random motion detection (10% chance)
            motion_detected = random.random() < 0.1
            if motion_detected:
                self.sensors['activity_count'] += 1
            
            data = {
                'type': 'sensor_data',
                'device_id': self.device_id,
                'device_type': self.device_type,
                'timestamp': timestamp,
                'readings': {
                    'motion_detected': motion_detected,
                    'activity_count': self.sensors['activity_count'],
                    'battery': random.randint(70, 100)
                }
            }
            
        else:  # pressure sensor
            # Simulate pressure changes
            self.sensors['pressure'] += random.uniform(-2, 2)
            self.sensors['pressure'] = max(980, min(1050, self.sensors['pressure']))
            
            data = {
                'type': 'sensor_data',
                'device_id': self.device_id,
                'device_type': self.device_type,
                'timestamp': timestamp,
                'readings': {
                    'pressure': round(self.sensors['pressure'], 2),
                    'altitude': round((1013.25 - self.sensors['pressure']) * 8, 1),
                    'battery': random.randint(90, 100)
                }
            }
            
        return data
    
    def send_data(self):
        """Send data to the server"""
        try:
            # Create socket connection
            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.connect((self.host, self.port))
            
            # Generate and send data
            data = self.generate_data()
            client.send(json.dumps(data).encode())
            
            # Receive response
            response = client.recv(config.BUFFER_SIZE)
            if response:
                resp_data = json.loads(response.decode())
                if resp_data.get('attack_detected'):
                    print(f"{Fore.YELLOW}⚠️  Device {self.device_id}: Attack in progress!{Style.RESET_ALL}")
                    
            client.close()
            return True
            
        except ConnectionRefusedError:
            print(f"{Fore.RED}✗ Device {self.device_id}: Cannot connect to server{Style.RESET_ALL}")
            return False
        except Exception as e:
            print(f"{Fore.RED}✗ Device {self.device_id}: Error - {e}{Style.RESET_ALL}")
            return False
    
    def run(self):
        """Main device loop"""
        print(f"{Fore.GREEN}✓ Device {self.device_id} ({self.device_type}) started{Style.RESET_ALL}")
        
        while self.running:
            # Send data
            success = self.send_data()
            
            if success:
                # Normal behavior: wait random interval
                wait_time = random.uniform(
                    config.NORMAL_SEND_INTERVAL[0],
                    config.NORMAL_SEND_INTERVAL[1]
                )
                # Add jitter for realism
                wait_time += random.uniform(-config.NORMAL_JITTER, config.NORMAL_JITTER)
                wait_time = max(1, wait_time)  # Minimum 1 second
            else:
                # If connection failed, retry sooner
                wait_time = 2
                
            time.sleep(wait_time)
    
    def stop(self):
        """Stop the device"""
        self.running = False
        print(f"{Fore.YELLOW}Device {self.device_id} stopped{Style.RESET_ALL}")

class DeviceManager:
    """Manages multiple IoT devices"""
    
    def __init__(self, num_devices):
        self.devices = []
        self.threads = []
        
        # Device type distribution
        device_types = [
            "temperature_sensor",
            "temperature_sensor",
            "motion_sensor",
            "pressure_sensor",
            "temperature_sensor"
        ]
        
        for i in range(num_devices):
            device_type = device_types[i % len(device_types)]
            device = IoTDevice(f"DEV_{i+1:03d}", device_type)
            self.devices.append(device)
    
    def start_all(self):
        """Start all devices"""
        print(f"""
{Fore.CYAN}{'='*60}
Starting IoT Device Simulation
{'='*60}
Number of Devices: {len(self.devices)}
Device Types: Temperature, Motion, Pressure sensors
Send Interval: {config.NORMAL_SEND_INTERVAL[0]}-{config.NORMAL_SEND_INTERVAL[1]} seconds
{'='*60}{Style.RESET_ALL}
        """)
        
        for device in self.devices:
            thread = threading.Thread(target=device.run)
            thread.daemon = True
            thread.start()
            self.threads.append(thread)
            time.sleep(0.1)  # Stagger startup
    
    def stop_all(self):
        """Stop all devices"""
        for device in self.devices:
            device.stop()
        
        for thread in self.threads:
            thread.join(timeout=2)

if __name__ == "__main__":
    try:
        manager = DeviceManager(config.NORMAL_DEVICES)
        manager.start_all()
        
        # Keep running until interrupted
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Stopping all devices...{Style.RESET_ALL}")
        manager.stop_all()
        print(f"{Fore.GREEN}All devices stopped{Style.RESET_ALL}")