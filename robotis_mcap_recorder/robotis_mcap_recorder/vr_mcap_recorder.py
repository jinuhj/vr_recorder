#!/usr/bin/env python3
"""
MCAP Recorder for ROBOTIS Vuer VR Application

Records dual-arm robot data (arm trajectories, hand joints, poses) from the VR interface
in MCAP format for offline analysis, training, and playback.

Features:
- Records hand joint positions and poses
- Records arm trajectory commands
- Records base and gripper commands
- Timestamps all data with ROS clock
- Supports SG2 (gripper/arm), SH5 (humanoid), and HX5 (hand-only) models
- Configurable recording directory and filename
- Easy start/stop control via ROS service
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, List, Any
import json
import numpy as np

import rclpy
from rclpy.node import Node
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor

# Message types
from geometry_msgs.msg import PoseStamped, Twist
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from std_msgs.msg import Bool
from sensor_msgs.msg import JointState

# MCAP and data handling
try:
    from mcap.writer import Writer
    from mcap.well_known_schemas import Protobuf, Json, ROS2msg
    MCAP_AVAILABLE = True
except ImportError:
    MCAP_AVAILABLE = False
    print("Warning: mcap package not found. Install with: pip install mcap")


class VRMCAPRecorder(Node):
    """
    Records all VR teleoperation data to MCAP format.
    
    Subscribes to:
    - Left/right hand joint positions
    - Arm poses and trajectories
    - Base commands (velocity)
    - Gripper commands
    - Head pose (for full-body models)
    
    Publishes:
    - /recording/status: Bool - whether recording is active
    
    Services:
    - /recording/start: Start recording
    - /recording/stop: Stop recording
    """
    
    def __init__(self):
        super().__init__('vr_mcap_recorder')
        
        # Declare parameters
        self.declare_parameter('output_dir', 
                              str(Path.home() / 'vuer_recordings'))
        self.declare_parameter('robot_model', 'sh5')  # sh5, sg2, hx5
        self.declare_parameter('auto_start', False)
        self.declare_parameter('buffer_size', 1000)  # Max messages to buffer before writing
        
        # Get parameters
        self.output_dir = Path(self.get_parameter('output_dir').value)
        self.robot_model = self.get_parameter('robot_model').value
        self.buffer_size = self.get_parameter('buffer_size').value
        self.auto_start = self.get_parameter('auto_start').value
        
        # Create output directory if it doesn't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Recording state
        self.is_recording = False
        self.mcap_writer: Optional[Writer] = None
        self.recording_file: Optional[str] = None
        self.message_count = 0
        self.start_time = None
        
        # Message buffers (for efficient batching)
        self.message_buffer: Dict[str, List[tuple]] = {}
        
        # Setup callback group for thread safety
        callback_group = ReentrantCallbackGroup()
        
        # Create subscriptions based on robot model
        self._create_subscriptions(callback_group)
        
        # Create publishers
        self.status_pub = self.create_publisher(
            Bool, '/recording/status', 10, callback_group=callback_group)
        
        # Create services
        self.srv_start = self.create_service(
            Bool, '/recording/start', self._handle_start_recording, 
            callback_group=callback_group)
        self.srv_stop = self.create_service(
            Bool, '/recording/stop', self._handle_stop_recording,
            callback_group=callback_group)
        
        self.get_logger().info(f'VR MCAP Recorder initialized for model: {self.robot_model}')
        self.get_logger().info(f'Output directory: {self.output_dir}')
        self.get_logger().info(f'MCAP available: {MCAP_AVAILABLE}')
        
        # Auto-start if configured
        if self.auto_start:
            self.get_logger().info('Auto-starting recording...')
            self._start_recording()
    
    def _create_subscriptions(self, callback_group):
        """Create subscriptions based on robot model."""
        
        if self.robot_model in ['sh5', 'sg2']:
            # Hand joint subscriptions
            self.create_subscription(
                JointState,
                '/left_hand/hand_joint_pos',
                lambda msg: self._on_hand_joints(msg, 'left'),
                10,
                callback_group=callback_group
            )
            self.create_subscription(
                JointState,
                '/right_hand/hand_joint_pos',
                lambda msg: self._on_hand_joints(msg, 'right'),
                10,
                callback_group=callback_group
            )
            
            # Arm pose subscriptions
            self.create_subscription(
                PoseStamped,
                '/l_wrist_rviz_pose',
                lambda msg: self._on_pose(msg, 'l_wrist'),
                10,
                callback_group=callback_group
            )
            self.create_subscription(
                PoseStamped,
                '/r_wrist_rviz_pose',
                lambda msg: self._on_pose(msg, 'r_wrist'),
                10,
                callback_group=callback_group
            )
            self.create_subscription(
                PoseStamped,
                '/l_shoulder_pose',
                lambda msg: self._on_pose(msg, 'l_shoulder'),
                10,
                callback_group=callback_group
            )
            self.create_subscription(
                PoseStamped,
                '/r_shoulder_pose',
                lambda msg: self._on_pose(msg, 'r_shoulder'),
                10,
                callback_group=callback_group
            )
        
        if self.robot_model == 'sh5':
            # Full-body model subscriptions
            self.create_subscription(
                PoseStamped,
                '/head_pose',
                lambda msg: self._on_pose(msg, 'head'),
                10,
                callback_group=callback_group
            )
            self.create_subscription(
                Twist,
                '/cmd_vel',
                self._on_base_velocity,
                10,
                callback_group=callback_group
            )
            
            # Trajectory subscriptions for head and lift
            self.create_subscription(
                JointTrajectory,
                '/head_trajectory_controller/joint_trajectory',
                lambda msg: self._on_trajectory(msg, 'head'),
                10,
                callback_group=callback_group
            )
            self.create_subscription(
                JointTrajectory,
                '/lift_trajectory_controller/joint_trajectory',
                lambda msg: self._on_trajectory(msg, 'lift'),
                10,
                callback_group=callback_group
            )
        
        # Common trajectory subscriptions
        for side in ['left', 'right']:
            self.create_subscription(
                JointTrajectory,
                f'/{side}_arm_controller/joint_trajectory',
                lambda msg, s=side: self._on_trajectory(msg, f'{s}_arm'),
                10,
                callback_group=callback_group
            )
            self.create_subscription(
                JointTrajectory,
                f'/{side}_gripper_controller/joint_trajectory',
                lambda msg, s=side: self._on_trajectory(msg, f'{s}_gripper'),
                10,
                callback_group=callback_group
            )
        
        # Reactivation signal (teleoperation enable/disable)
        self.create_subscription(
            Bool,
            '/reactivate',
            self._on_reactivate,
            10,
            callback_group=callback_group
        )
    
    def _on_hand_joints(self, msg: JointState, side: str):
        """Handle hand joint position data."""
        if not self.is_recording:
            return
        
        self._buffer_message(f'hand_joints_{side}', {
            'timestamp': self.get_clock().now().to_msg().sec,
            'nanosec': self.get_clock().now().to_msg().nanosec,
            'side': side,
            'position': list(msg.position),
            'velocity': list(msg.velocity) if msg.velocity else [],
            'effort': list(msg.effort) if msg.effort else [],
            'name': list(msg.name) if msg.name else []
        })
    
    def _on_pose(self, msg: PoseStamped, frame: str):
        """Handle pose data (wrist, shoulder, head)."""
        if not self.is_recording:
            return
        
        self._buffer_message(f'pose_{frame}', {
            'timestamp': msg.header.stamp.sec,
            'nanosec': msg.header.stamp.nanosec,
            'frame_id': msg.header.frame_id,
            'position': [msg.pose.position.x, msg.pose.position.y, msg.pose.position.z],
            'orientation': [msg.pose.orientation.x, msg.pose.orientation.y, 
                          msg.pose.orientation.z, msg.pose.orientation.w]
        })
    
    def _on_trajectory(self, msg: JointTrajectory, controller: str):
        """Handle joint trajectory commands."""
        if not self.is_recording:
            return
        
        trajectory_data = []
        for point in msg.points:
            trajectory_data.append({
                'positions': list(point.positions),
                'velocities': list(point.velocities) if point.velocities else [],
                'accelerations': list(point.accelerations) if point.accelerations else [],
                'effort': list(point.effort) if point.effort else [],
                'time_from_start': {
                    'sec': point.time_from_start.sec,
                    'nsec': point.time_from_start.nanosec
                }
            })
        
        self._buffer_message(f'trajectory_{controller}', {
            'timestamp': msg.header.stamp.sec,
            'nanosec': msg.header.stamp.nanosec,
            'joint_names': list(msg.joint_names),
            'points': trajectory_data
        })
    
    def _on_base_velocity(self, msg: Twist):
        """Handle base velocity commands."""
        if not self.is_recording:
            return
        
        self._buffer_message('base_velocity', {
            'timestamp': self.get_clock().now().to_msg().sec,
            'nanosec': self.get_clock().now().to_msg().nanosec,
            'linear': [msg.linear.x, msg.linear.y, msg.linear.z],
            'angular': [msg.angular.x, msg.angular.y, msg.angular.z]
        })
    
    def _on_reactivate(self, msg: Bool):
        """Handle reactivation signal (teleoperation enable/disable)."""
        if not self.is_recording:
            return
        
        self._buffer_message('reactivate', {
            'timestamp': self.get_clock().now().to_msg().sec,
            'nanosec': self.get_clock().now().to_msg().nanosec,
            'active': msg.data
        })
    
    def _buffer_message(self, topic_name: str, data: Dict[str, Any]):
        """Buffer a message for batch writing."""
        if topic_name not in self.message_buffer:
            self.message_buffer[topic_name] = []
        
        self.message_buffer[topic_name].append((self.get_clock().now(), data))
        self.message_count += 1
        
        # Write to MCAP if buffer is full
        if self.message_count % self.buffer_size == 0:
            self._flush_buffer()
    
    def _flush_buffer(self):
        """Write buffered messages to MCAP file."""
        if not self.is_recording or not self.mcap_writer:
            return
        
        try:
            for topic_name, messages in self.message_buffer.items():
                for timestamp, data in messages:
                    # Serialize as JSON
                    json_data = json.dumps(data).encode('utf-8')
                    
                    # Write to MCAP
                    self.mcap_writer.write_message(
                        topic=f'/vuer/{self.robot_model}/{topic_name}',
                        message=json_data,
                        log_time=timestamp.nanoseconds
                    )
            
            self.message_buffer.clear()
            
        except Exception as e:
            self.get_logger().error(f'Error flushing buffer: {e}')
    
    def _start_recording(self):
        """Start recording to MCAP file."""
        if self.is_recording:
            self.get_logger().warn('Already recording')
            return
        
        if not MCAP_AVAILABLE:
            self.get_logger().error('MCAP not available. Install with: pip install mcap')
            return
        
        try:
            # Create filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'vuer_{self.robot_model}_{timestamp}.mcap'
            self.recording_file = str(self.output_dir / filename)
            
            # Create MCAP writer
            self.mcap_writer = Writer(open(self.recording_file, 'w+b'))
            
            self.is_recording = True
            self.start_time = self.get_clock().now()
            self.message_count = 0
            
            self.get_logger().info(f'Started recording to: {self.recording_file}')
            
            # Publish status
            status_msg = Bool()
            status_msg.data = True
            self.status_pub.publish(status_msg)
            
        except Exception as e:
            self.get_logger().error(f'Failed to start recording: {e}')
            self.is_recording = False
            self.mcap_writer = None
    
    def _stop_recording(self):
        """Stop recording and close MCAP file."""
        if not self.is_recording:
            self.get_logger().warn('Not currently recording')
            return
        
        try:
            # Flush remaining messages
            self._flush_buffer()
            
            # Close MCAP writer
            if self.mcap_writer:
                self.mcap_writer.finish()
                self.mcap_writer = None
            
            elapsed = (self.get_clock().now() - self.start_time).nanoseconds / 1e9
            
            self.get_logger().info(
                f'Stopped recording. File: {self.recording_file}\n'
                f'  Duration: {elapsed:.2f} seconds\n'
                f'  Messages recorded: {self.message_count}'
            )
            
            self.is_recording = False
            
            # Publish status
            status_msg = Bool()
            status_msg.data = False
            self.status_pub.publish(status_msg)
            
        except Exception as e:
            self.get_logger().error(f'Error stopping recording: {e}')
    
    def _handle_start_recording(self, request, response):
        """Service handler for starting recording."""
        self._start_recording()
        response.data = self.is_recording
        return response
    
    def _handle_stop_recording(self, request, response):
        """Service handler for stopping recording."""
        self._stop_recording()
        response.data = not self.is_recording
        return response


def main(args=None):
    rclpy.init(args=args)
    node = VRMCAPRecorder()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    executor.spin()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
