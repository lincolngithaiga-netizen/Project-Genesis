"""
Real-time monitoring dashboard for IoT DoS Detection System
"""

import time
import json
import socket
import threading
from datetime import datetime
from collections import deque
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import numpy as np
from colorama import init, Fore, Style
import config

init(autoreset=True)

class Dashboard:
    """Real-time visualization dashboard"""
    
    def __init__(self):
        self.rate_history = deque(maxlen=60)  # Last 60 samples
        self.time_history = deque(maxlen=60)
        self.attack_status = []
        self.threshold_line = config.RATE_LIMIT
        
        # Setup plot
        plt.style.use('dark_background')
        self.fig, (self.ax1, self.ax2) = plt.subplots(2, 1, figsize=(12, 8))
        self.fig.suptitle('IoT Network Traffic Monitor', fontsize=16, color='white')
        
        self.setup_plots()
        
    def setup_plots(self):
        """Configure plot appearance"""
        # Rate plot
        self.ax1.set_ylabel('Request Rate (req/min)', color='cyan')
        self.ax1.set_xlabel('Time (seconds ago)')
        self.ax1.set_facecolor('black')
        self.ax1.grid(True, alpha=0.3)
        
        # Status plot
        self.ax2.set_ylabel('Attack Status', color='red')
        self.ax2.set_xlabel('Time (seconds ago)')
        self.ax2.set_facecolor('black')
        self.ax2.set_ylim(-0.5, 1.5)
        self.ax2.set_yticks([0, 1])
        self.ax2.set_yticklabels(['Normal', 'Attack'])
        self.ax2.grid(True, alpha=0.3)
        
    def update_data(self):
        """Fetch latest data from server (simulated)"""
        # In a real implementation, this would connect to server API
        # For demo, generate random data
        current_rate = np.random.normal(50, 20)
        if len(self.rate_history) > 30 and np.random.random() < 0.1:
            current_rate = np.random.normal(200, 50)  # Attack simulation
        
        is_attack = current_rate > self.threshold_line
        
        self.rate_history.append(current_rate)
        self.time_history.append(len(self.time_history))
        self.attack_status.append(1 if is_attack else 0)
        
        # Keep history manageable
        if len(self.attack_status) > 60:
            self.attack_status.pop(0)
            
        return current_rate, is_attack
    
    def animate(self, frame):
        """Update plots"""
        rate, is_attack = self.update_data()
        
        # Clear and redraw
        self.ax1.clear()
        self.ax2.clear()
        
        # Plot rate
        x = list(range(len(self.rate_history)))
        self.ax1.plot(x, list(self.rate_history), 'b-', linewidth=2, label='Request Rate')
        self.ax1.axhline(y=self.threshold_line, color='r', linestyle='--', 
                        label=f'Threshold ({self.threshold_line})')
        
        # Fill attack regions
        if is_attack:
            self.ax1.fill_between(x, 0, self.rate_history[-1], alpha=0.3, color='red')
        
        self.ax1.set_ylabel('Requests per Minute', color='cyan')
        self.ax1.set_xlabel('Time (seconds ago)')
        self.ax1.legend(loc='upper left')
        self.ax1.grid(True, alpha=0.3)
        
        # Plot attack status
        if self.attack_status:
            self.ax2.plot(x[-len(self.attack_status):], self.attack_status, 
                         'r-' if is_attack else 'g-', linewidth=2)
            self.ax2.fill_between(x[-len(self.attack_status):], 0, self.attack_status, 
                                 alpha=0.5, color='red' if is_attack else 'green')
        
        self.ax2.set_ylabel('Attack Status', color='red')
        self.ax2.set_xlabel('Time (seconds ago)')
        self.ax2.set_ylim(-0.5, 1.5)
        self.ax2.set_yticks([0, 1])
        self.ax2.set_yticklabels(['Normal', 'Attack'])
        self.ax2.grid(True, alpha=0.3)
        
        # Update title with current status
        status_text = "🚨 ATTACK IN PROGRESS" if is_attack else "✅ SYSTEM NORMAL"
        color = 'red' if is_attack else 'green'
        self.fig.suptitle(f'IoT Network Traffic Monitor - {status_text}', 
                         fontsize=16, color=color)
        
    def run(self):
        """Start the dashboard"""
        print(f"""
{Fore.GREEN}{'='*60}
Starting Real-time Dashboard
{'='*60}
Threshold: {self.threshold_line} requests/minute
Update Interval: 1 second
{'='*60}
Close the plot window to exit dashboard
{Style.RESET_ALL}
        """)
        
        ani = animation.FuncAnimation(self.fig, self.animate, interval=1000)
        plt.tight_layout()
        plt.show()

if __name__ == "__main__":
    dashboard = Dashboard()
    dashboard.run()