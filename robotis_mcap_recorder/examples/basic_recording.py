#!/usr/bin/env python3
"""
Example: Simple MCAP recording control

Demonstrates how to:
1. Start/stop recording via ROS 2 services
2. Monitor recording status
3. Automate recording for batch demonstrations
"""

import rclpy
from rclpy.node import Node
from std_srvs.srv import SetBool
import time
from pathlib import Path


class RecordingController(Node):
    """Control recording via ROS 2 services."""
    
    def __init__(self):
        super().__init__('recording_controller')
        
        # Create service clients
        self.start_trajectory_client = self.create_client(
            SetBool, '/recording/start')
        self.stop_trajectory_client = self.create_client(
            SetBool, '/recording/stop')
        self.start_camera_client = self.create_client(
            SetBool, '/camera_recording/start')
        self.stop_camera_client = self.create_client(
            SetBool, '/camera_recording/stop')
        
        # Wait for services
        self.get_logger().info('Waiting for recording services...')
        self.start_trajectory_client.wait_for_service(timeout_sec=5.0)
        self.stop_trajectory_client.wait_for_service(timeout_sec=5.0)
    
    def start_recording(self):
        """Start both trajectory and camera recording."""
        self.get_logger().info('Starting recording...')
        
        # Start trajectory recording
        request = SetBool.Request()
        request.data = True
        self.start_trajectory_client.call_async(request)
        
        # Start camera recording if available
        try:
            self.start_camera_client.call_async(request)
        except:
            self.get_logger().warn('Camera recording service not available')
        
        time.sleep(0.5)
        self.get_logger().info('Recording started')
    
    def stop_recording(self):
        """Stop both trajectory and camera recording."""
        self.get_logger().info('Stopping recording...')
        
        # Stop trajectory recording
        request = SetBool.Request()
        request.data = True
        self.stop_trajectory_client.call_async(request)
        
        # Stop camera recording if available
        try:
            self.stop_camera_client.call_async(request)
        except:
            self.get_logger().warn('Camera recording service not available')
        
        time.sleep(0.5)
        self.get_logger().info('Recording stopped')
    
    def record_demonstration(self, duration_seconds: float, name: str = 'demo'):
        """Record a single demonstration."""
        self.get_logger().info(f'Recording demonstration: {name} ({duration_seconds}s)')
        
        self.start_recording()
        time.sleep(duration_seconds)
        self.stop_recording()
        
        self.get_logger().info(f'Demonstration complete: {name}')


def main():
    rclpy.init()
    node = RecordingController()
    
    # Example 1: Simple recording
    print("\n=== Example 1: Simple Recording ===")
    node.start_recording()
    print("Recording for 10 seconds... (perform your task)")
    time.sleep(10)
    node.stop_recording()
    
    # Example 2: Batch recording multiple demonstrations
    print("\n=== Example 2: Batch Recording (3 demonstrations) ===")
    for i in range(1, 4):
        print(f"\n--- Demonstration {i} ---")
        node.record_demonstration(
            duration_seconds=15,
            name=f'pick_and_place_{i}'
        )
        time.sleep(3)  # Wait between demonstrations
    
    print("\n✓ Recording complete!")
    print(f"  Check ~/vuer_recordings/ for files")
    
    rclpy.shutdown()


if __name__ == '__main__':
    main()
