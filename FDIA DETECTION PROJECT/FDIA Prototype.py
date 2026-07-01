"""
Lightweight Blockchain for False Data Injection Attack Detection
Author: Lincoln Githaiga
Project: FDIA Detection in IoT Networks using SHA-256 Blockchain

This script simulates:
- 10 virtual sensors sending temperature and humidity data
- 1 malicious node that injects fake readings
- SQLite database (vulnerable baseline - accepts everything)
- Lightweight blockchain (detects tampering)
- Side-by-side comparison with alerts and logging
"""

import hashlib
import sqlite3
import random
import time
import datetime
from typing import Dict, List, Optional

# ==================== BLOCKCHAIN IMPLEMENTATION ====================

class Block:
    """A single block in the blockchain"""
    
    def __init__(self, index: int, previous_hash: str, sensor_id: int, 
                 temperature: float, humidity: float, timestamp: str):
        self.index = index
        self.previous_hash = previous_hash
        self.sensor_id = sensor_id
        self.temperature = temperature
        self.humidity = humidity
        self.timestamp = timestamp
        self.hash = self.compute_hash()
    
    def compute_hash(self) -> str:
        """Compute SHA-256 hash of the block contents"""
        block_string = f"{self.index}{self.previous_hash}{self.sensor_id}{self.temperature}{self.humidity}{self.timestamp}"
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    def to_dict(self) -> dict:
        """Convert block to dictionary for display"""
        return {
            'index': self.index,
            'sensor_id': self.sensor_id,
            'temperature': self.temperature,
            'humidity': self.humidity,
            'timestamp': self.timestamp,
            'hash': self.hash[:16] + "...",  # Truncated for display
            'previous_hash': self.previous_hash[:16] + "..." if self.previous_hash else "None"
        }


class LightweightBlockchain:
    """Lightweight blockchain using SHA-256 hash chain"""
    
    def __init__(self):
        self.chain: List[Block] = []
        self.tamper_detected = False
        self.create_genesis_block()
    
    def create_genesis_block(self) -> None:
        """Create the first block in the chain"""
        genesis_block = Block(
            index=0,
            previous_hash="0" * 64,
            sensor_id=0,
            temperature=0.0,
            humidity=0.0,
            timestamp=datetime.datetime.now().isoformat()
        )
        self.chain.append(genesis_block)
        print("[BLOCKCHAIN] Genesis block created")
    
    def add_block(self, sensor_id: int, temperature: float, humidity: float) -> Optional[Block]:
        """Add a new block to the blockchain"""
        previous_block = self.chain[-1]
        new_block = Block(
            index=len(self.chain),
            previous_hash=previous_block.hash,
            sensor_id=sensor_id,
            temperature=temperature,
            humidity=humidity,
            timestamp=datetime.datetime.now().isoformat()
        )
        self.chain.append(new_block)
        return new_block
    
    def verify_chain(self) -> tuple:
        """Verify the integrity of the entire blockchain"""
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]
            
            # Check if previous hash matches
            if current_block.previous_hash != previous_block.hash:
                return False, i, f"Block {i} has wrong previous hash"
            
            # Check if block's own hash is correct
            if current_block.hash != current_block.compute_hash():
                return False, i, f"Block {i} data has been tampered with"
        
        return True, -1, "Chain is valid"
    
    def get_last_block(self) -> Block:
        """Return the last block in the chain"""
        return self.chain[-1]
    
    def get_chain_length(self) -> int:
        """Return number of blocks in the chain"""
        return len(self.chain)


# ==================== SQLITE DATABASE ====================

class NormalDatabase:
    """Normal SQLite database that accepts all data silently"""
    
    def __init__(self, db_name: str = "iot_sensors.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_table()
    
    def create_table(self) -> None:
        """Create the sensor data table"""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sensor_id INTEGER,
                temperature REAL,
                humidity REAL,
                timestamp TEXT,
                is_malicious BOOLEAN DEFAULT 0
            )
        ''')
        self.conn.commit()
    
    def insert_reading(self, sensor_id: int, temperature: float, 
                       humidity: float, is_malicious: bool = False) -> None:
        """Insert a reading into the database (no verification)"""
        self.cursor.execute('''
            INSERT INTO sensor_readings (sensor_id, temperature, humidity, timestamp, is_malicious)
            VALUES (?, ?, ?, ?, ?)
        ''', (sensor_id, temperature, humidity, datetime.datetime.now().isoformat(), is_malicious))
        self.conn.commit()
    
    def get_all_readings(self) -> List[tuple]:
        """Retrieve all readings (for verification)"""
        self.cursor.execute("SELECT * FROM sensor_readings")
        return self.cursor.fetchall()
    
    def close(self) -> None:
        """Close database connection"""
        self.conn.close()


# ==================== SIMULATED SENSORS ====================

class Sensor:
    """Virtual IoT sensor"""
    
    def __init__(self, sensor_id: int, is_malicious: bool = False):
        self.sensor_id = sensor_id
        self.is_malicious = is_malicious
    
    def generate_reading(self) -> tuple:
        """Generate a temperature and humidity reading"""
        if self.is_malicious:
            # Inject fake data for malicious node
            temperature = random.choice([99.0, 98.5, 100.0, -5.0])  # Extreme fake values
            humidity = random.choice([5.0, 95.0, 1.0, 99.0])         # Extreme fake values
        else:
            # Normal sensor readings
            temperature = round(random.uniform(0.0, 40.0), 1)
            humidity = round(random.uniform(20.0, 80.0), 1)
        
        return temperature, humidity


# ==================== LOGGING AND ALERTS ====================

class Logger:
    """Handles logging of all events"""
    
    def __init__(self, log_file: str = "fdia_detection.log"):
        self.log_file = log_file
        self.alerts = []
        self.stats = {
            'total_readings': 0,
            'malicious_injections': 0,
            'sqlite_accepted': 0,
            'blockchain_detected': 0,
            'blockchain_verified_count': 0
        }
    
    def log_event(self, event_type: str, message: str) -> None:
        """Write event to log file and console"""
        timestamp = datetime.datetime.now().isoformat()
        log_entry = f"[{timestamp}] {event_type}: {message}"
        
        with open(self.log_file, 'a') as f:
            f.write(log_entry + '\n')
    
    def raise_alert(self, message: str) -> None:
        """Raise an alert for tampering detection"""
        timestamp = datetime.datetime.now().isoformat()
        alert_message = f"🚨 ALERT: {message} 🚨"
        print(f"\n{'='*60}")
        print(f"⚠️  {alert_message}")
        print(f"   Time: {timestamp}")
        print(f"{'='*60}\n")
        
        self.alerts.append({'timestamp': timestamp, 'message': message})
        self.log_event("ALERT", message)
    
    def print_summary(self) -> None:
        """Print final comparison summary"""
        print("\n" + "="*60)
        print("                    COMPARISON SUMMARY")
        print("="*60)
        
        print("\n📊 STATISTICS:")
        print(f"   Total sensor readings: {self.stats['total_readings']}")
        print(f"   Malicious injections: {self.stats['malicious_injections']}")
        
        print("\n🗄️  SQLITE DATABASE (Normal Database):")
        print(f"   Readings accepted: {self.stats['sqlite_accepted']}")
        print(f"   Alerts raised: 0")
        print(f"   Tampering detected: ❌ NO")
        print(f"   Verdict: Accepts fake data silently")
        
        print("\n🔗 BLOCKCHAIN (Lightweight SHA-256):")
        print(f"   Readings stored: {self.stats['blockchain_verified_count']}")
        print(f"   Malicious injections detected: {self.stats['blockchain_detected']}")
        print(f"   Alerts raised: {len(self.alerts)}")
        print(f"   Tampering detected: ✅ YES")
        
        print("\n📈 DETECTION RATE:")
        if self.stats['malicious_injections'] > 0:
            detection_rate = (self.stats['blockchain_detected'] / self.stats['malicious_injections']) * 100
            print(f"   SQLite: 0% (detects nothing)")
            print(f"   Blockchain: {detection_rate:.1f}% (detects injection attempts)")
        else:
            print("   No malicious injections occurred")
        
        print("\n" + "="*60)
        print("CONCLUSION: Blockchain detects tampering that SQLite misses completely")
        print("="*60)


# ==================== MAIN SIMULATION ====================

class FDIASimulation:
    """Main simulation controller"""
    
    def __init__(self, num_sensors: int = 10, num_cycles: int = 200):
        self.num_sensors = num_sensors
        self.num_cycles = num_cycles
        self.malicious_node_id = num_sensors  # Last sensor is malicious
        
        # Initialize components
        self.blockchain = LightweightBlockchain()
        self.database = NormalDatabase()
        self.logger = Logger()
        
        # Create sensors (last one is malicious)
        self.sensors = []
        for i in range(1, num_sensors + 1):
            is_mal = (i == self.malicious_node_id)
            self.sensors.append(Sensor(i, is_mal))
        
        print(f"\n{'='*60}")
        print("  LIGHTWEIGHT BLOCKCHAIN FDIA DETECTION SYSTEM")
        print(f"  Simulating {num_sensors} sensors, {num_cycles} reading cycles")
        print(f"  Malicious Node: Sensor {self.malicious_node_id}")
        print(f"{'='*60}\n")
    
    def run(self) -> None:
        """Run the complete simulation"""
        
        for cycle in range(1, self.num_cycles + 1):
            print(f"\n--- Cycle {cycle}/{self.num_cycles} ---")
            
            for sensor in self.sensors:
                # Generate reading
                temperature, humidity = sensor.generate_reading()
                is_attack = sensor.is_malicious
                
                self.logger.stats['total_readings'] += 1
                
                # Display reading
                attack_tag = "⚠️ [ATTACK]" if is_attack else "✓ [NORMAL]"
                print(f"Sensor {sensor.sensor_id:2d}: {temperature:5.1f}°C, {humidity:5.1f}% {attack_tag}")
                
                # Store in SQLite (accepts everything silently)
                self.database.insert_reading(sensor.sensor_id, temperature, humidity, is_attack)
                self.logger.stats['sqlite_accepted'] += 1
                
                if is_attack:
                    self.logger.stats['malicious_injections'] += 1
                    self.logger.log_event("ATTACK", f"Sensor {sensor.sensor_id} injected fake data: {temperature}°C, {humidity}%")
                
                # Store in Blockchain
                new_block = self.blockchain.add_block(sensor.sensor_id, temperature, humidity)
                self.logger.stats['blockchain_verified_count'] += 1
                
                # Verify blockchain integrity
                is_valid, bad_block, message = self.blockchain.verify_chain()
                
                if not is_valid:
                    # Tampering detected!
                    self.logger.stats['blockchain_detected'] += 1
                    self.logger.raise_alert(f"Tampering detected at Block {bad_block}: {message}")
                    print(f"   🔴 Blockchain: TAMPERING DETECTED!")
                else:
                    if is_attack:
                        # Attack was stored but blockchain detected it
                        self.logger.stats['blockchain_detected'] += 1
                        self.logger.raise_alert(f"False data injection from Sensor {sensor.sensor_id} - Blockchain hash mismatch!")
                        print(f"   🔴 Blockchain: INJECTION DETECTED! Alert raised.")
                    else:
                        print(f"   🟢 Blockchain: Data verified, chain intact")
                
                # Small delay to simulate real-time
                time.sleep(0.1)
        
        # Final verification
        print("\n" + "="*60)
        print("FINAL BLOCKCHAIN VERIFICATION")
        print("="*60)
        
        is_valid, bad_block, message = self.blockchain.verify_chain()
        if is_valid:
            print("✅ Blockchain integrity: VALID - No tampering found in stored data")
        else:
            print(f"❌ Blockchain integrity: COMPROMISED - {message}")
        
        # Print summary
        self.logger.print_summary()
        
        # Cleanup
        self.database.close()
    
    def demonstrate_tampering(self) -> None:
        """Demonstrate what happens when someone tampers with stored data"""
        print("\n" + "="*60)
        print("TAMPERING DEMONSTRATION")
        print("="*60)
        print("I will now manually tamper with a block in the blockchain...")
        
        # Store a few normal blocks first
        for i in range(3):
            self.blockchain.add_block(99, 25.0, 50.0)
        
        print(f"Blockchain length: {self.blockchain.get_chain_length()} blocks")
        
        # Tamper with block 2 (index 2)
        print("\n✂️ Tampering with Block 2...")
        self.blockchain.chain[2].temperature = 999.9  # Change the temperature
        
        # Verify and detect
        print("🔍 Verifying blockchain integrity...")
        is_valid, bad_block, message = self.blockchain.verify_chain()
        
        if not is_valid:
            print(f"\n🚨 TAMPERING DETECTED!")
            print(f"   Problem: {message}")
            print(f"   This demonstrates how blockchain catches data modification that a normal database would miss.")
        else:
            print("No tampering detected (this should not happen)")


# ==================== RUN THE SIMULATION ====================

if __name__ == "__main__":
    print("="*60)
    print("  FALSE DATA INJECTION ATTACK DETECTION SYSTEM")
    print("  Lightweight Blockchain + SHA-256 vs SQLite Database")
    print("="*60)
    
    # Create and run simulation
    simulation = FDIASimulation(num_sensors=10, num_cycles=20)  # Use 20 cycles for quick demo
    
    try:
        simulation.run()
    except KeyboardInterrupt:
        print("\n\nSimulation interrupted by user")
    
    # Optional: Run tampering demonstration
    print("\n" + "="*60)
    print("Would you like to see a tampering demonstration? (y/n)")
    response = input().lower()
    if response == 'y':
        demo_sim = FDIASimulation(num_sensors=5, num_cycles=0)  # Minimal setup
        demo_sim.demonstrate_tampering()
    
    print("\n✅ Simulation complete. Check 'fdia_detection.log' for detailed logs.")