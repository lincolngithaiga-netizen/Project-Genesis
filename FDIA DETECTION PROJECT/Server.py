"""
IoT Server with DoS Attack Detection Engine
Implements sliding window rate-based detection
"""

import socket
import threading
import time
import json
from datetime import datetime
from collections import deque
import logging
from colorama import init, Fore, Style
import config

# Initialize colorama for colored console output
init(autoreset=True)

class DoSDetectionServer:
    """Main server class with DoS detection capabilities"""
    
    def __init__(self):
        self.host = config.HOST
        self.port = config.PORT
        self.time_window = config.TIME_WINDOW
        self.rate_limit = config.RATE_LIMIT
        self.alert_cooldown = config.ALERT_COOLDOWN
        
        # Track request timestamps
        self.request_times = deque()
        self.lock = threading.Lock()
        
        # Statistics
        self.total_requests = 0
        self.attack_detected = False
        self.last_alert_time = 0
        self.attack_start_time = None
        self.attack_end_time = None
        
        # Per-IP tracking (for distributed detection)
        self.ip_requests = {}
        
        # Setup logging
        self.setup_logging()
        
        # Start monitoring thread
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(target=self.monitor_requests)
        self.monitor_thread.daemon = True
        
        # Start statistics thread
        self.stats_thread = threading.Thread(target=self.report_statistics)
        self.stats_thread.daemon = True
        
    def setup_logging(self):
        """Configure logging to file and console"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(config.LOG_FILE),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def add_request(self, ip_address):
        """Record an incoming request with timestamp"""
        with self.lock:
            current_time = time.time()
            self.request_times.append(current_time)
            self.total_requests += 1
            
            # Track per-IP requests
            if ip_address not in self.ip_requests:
                self.ip_requests[ip_address] = deque()
            self.ip_requests[ip_address].append(current_time)
            
            # Clean old entries from per-IP tracking
            while (self.ip_requests[ip_address] and 
                   self.ip_requests[ip_address][0] < current_time - self.time_window):
                self.ip_requests[ip_address].popleft()
    
    def get_request_rate(self):
        """Calculate current request rate"""
        with self.lock:
            current_time = time.time()
            # Remove requests outside time window
            while self.request_times and self.request_times[0] < current_time - self.time_window:
                self.request_times.popleft()
            return len(self.request_times)
    
    def detect_attack(self):
        """Detect if current traffic pattern indicates DoS attack"""
        rate = self.get_request_rate()
        
        if rate > self.rate_limit:
            if not self.attack_detected:
                self.attack_detected = True
                self.attack_start_time = time.time()
                return True, rate
            else:
                return True, rate
        else:
            if self.attack_detected:
                self.attack_detected = False
                self.attack_end_time = time.time()
            return False, rate
    
    def monitor_requests(self):
        """Continuous monitoring thread"""
        while self.monitoring_active:
            is_attack, rate = self.detect_attack()
            
            if is_attack:
                current_time = time.time()
                if current_time - self.last_alert_time > self.alert_cooldown:
                    self.trigger_alert(rate)
                    self.last_alert_time = current_time
                    
                    # Log top attacking IPs
                    self.log_top_attackers()
            
            time.sleep(1)  # Check every second
    
    def trigger_alert(self, rate):
        """Trigger an alert when DoS attack is detected"""
        alert_msg = f"""
{Fore.RED}{'='*60}
🚨 DoS ATTACK DETECTED! 🚨
{'='*60}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Request Rate: {rate} requests/{self.time_window} seconds
Threshold: {self.rate_limit} requests/{self.time_window} seconds
Excess: {rate - self.rate_limit} requests above threshold
Total Requests Processed: {self.total_requests}
{'='*60}{Style.RESET_ALL}
        """
        print(alert_msg)
        
        # Log to file
        self.logger.warning(f"DoS ATTACK DETECTED - Rate: {rate}, Threshold: {self.rate_limit}")
        
        # Write to alert file
        with open(config.ALERT_FILE, 'a') as f:
            f.write(f"{datetime.now().isoformat()} - ATTACK - Rate: {rate}\n")
    
    def log_top_attackers(self):
        """Identify and log potential attacking IPs"""
        with self.lock:
            attackers = []
            for ip, timestamps in self.ip_requests.items():
                if len(timestamps) > self.rate_limit / 2:  # Suspicious threshold
                    attackers.append((ip, len(timestamps)))
            
            if attackers:
                attackers.sort(key=lambda x: x[1], reverse=True)
                print(f"{Fore.YELLOW}Top Potential Attackers:{Style.RESET_ALL}")
                for ip, count in attackers[:5]:
                    print(f"  {ip}: {count} requests in {self.time_window}s")
    
    def report_statistics(self):
        """Periodically report system statistics"""
        while self.monitoring_active:
            time.sleep(config.STATS_INTERVAL)
            rate = self.get_request_rate()
            status = f"{Fore.RED}ATTACK{Style.RESET_ALL}" if self.attack_detected else f"{Fore.GREEN}Normal{Style.RESET_ALL}"
            
            stats = f"""
{Fore.CYAN}{'='*50}
STATISTICS REPORT - {datetime.now().strftime('%H:%M:%S')}
Status: {status}
Current Rate: {rate} req/{self.time_window}s
Total Requests: {self.total_requests}
Active Connections: {len(self.request_times)}
Threshold: {self.rate_limit} req/{self.time_window}s
{'='*50}{Style.RESET_ALL}
            """
            print(stats)
    
    def handle_client(self, client_socket, address):
        """Handle individual client connections"""
        ip_address = address[0]
        
        try:
            # Record the request
            self.add_request(ip_address)
            
            # Receive data
            data = client_socket.recv(config.BUFFER_SIZE)
            if data:
                # Parse if JSON, otherwise treat as raw
                try:
                    payload = json.loads(data.decode())
                    message_type = payload.get('type', 'unknown')
                    device_id = payload.get('device_id', 'unknown')
                except:
                    message_type = 'raw'
                    device_id = 'unknown'
                
                # Log normal traffic (optional - can be verbose)
                if not self.attack_detected:
                    print(f"{Fore.GREEN}✓{Style.RESET_ALL} Device {device_id} sent {message_type} data")
                
                # Send response
                response = json.dumps({
                    'status': 'received',
                    'timestamp': time.time(),
                    'attack_detected': self.attack_detected
                })
                client_socket.send(response.encode())
                
        except Exception as e:
            self.logger.error(f"Error handling client {address}: {e}")
        finally:
            client_socket.close()
    
    def start(self):
        """Start the server"""
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            server_socket.bind((self.host, self.port))
            server_socket.listen(config.MAX_CONNECTIONS)
            
            # Start monitoring threads
            self.monitor_thread.start()
            self.stats_thread.start()
            
            print(f"""
{Fore.GREEN}{'='*60}
IoT DoS Detection Server Started Successfully!
{'='*60}
Host: {self.host}
Port: {self.port}
Time Window: {self.time_window} seconds
Rate Limit: {self.rate_limit} requests/{self.time_window} seconds
{'='*60}
Waiting for connections...{Style.RESET_ALL}
            """)
            
            while True:
                client_socket, address = server_socket.accept()
                client_thread = threading.Thread(
                    target=self.handle_client,
                    args=(client_socket, address)
                )
                client_thread.daemon = True
                client_thread.start()
                
        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}Shutting down server...{Style.RESET_ALL}")
            self.monitoring_active = False
            server_socket.close()
        except Exception as e:
            self.logger.error(f"Server error: {e}")
            server_socket.close()

if __name__ == "__main__":
    server = DoSDetectionServer()
    server.start()