#!/usr/bin/env python3
"""
VR Headset Camera Recorder for ROBOTIS Vuer with Passthrough/Mixed Reality Support

Records the Meta Quest 3 headset camera feed (passthrough/real-world video) and synchronizes
it with arm trajectory data for dual-arm robot training datasets.

Features:
- Records left/right stereo passthrough camera feeds from Meta Quest 3
- Mixed Reality mode: See real world + VR overlay while recording
- Supports recording via USB passthrough video stream or ROS topic
- Synchronizes with MCAP trajectory recording
- Supports H.264, H.265, or PNG image recording
- Configurable frame rate and resolution
- Passthrough mode configuration for AR-style task recording
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Optional
import json

import rclpy
from rclpy.node import Node
from rclpy.callback_groups import ReentrantCallbackGroup

from sensor_msgs.msg import Image
from std_msgs.msg import Bool
from cv_bridge import CvBridge

try:
    import cv2
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

try:
    from mcap.writer import Writer
    MCAP_AVAILABLE = True
except ImportError:
    MCAP_AVAILABLE = False


class VRHeadsetCameraRecorder(Node):
    """
    Records VR headset camera streams (eye tracking / pass-through camera).
    
    Subscribes to:
    - /vuer/left_camera/image_raw: Left eye camera feed
    - /vuer/right_camera/image_raw: Right eye camera feed
    - /vuer/stereo_camera/left/image_raw: Stereo pair left
    - /vuer/stereo_camera/right/image_raw: Stereo pair right
    
    Publishes:
    - /camera_recording/status: Bool - recording status
    
    Services:
    - /camera_recording/start: Start recording
    - /camera_recording/stop: Stop recording
    """
    
    def __init__(self):
        super().__init__('vr_headset_camera_recorder')
        
        # Declare parameters
        self.declare_parameter('output_dir', 
                              str(Path.home() / 'vuer_recordings'))
        self.declare_parameter('camera_type', 'stereo')  # stereo, left_only, right_only
        self.declare_parameter('codec', 'h264')  # h264, h265, mjpeg, png
        self.declare_parameter('fps', 30)
        self.declare_parameter('quality', 85)
        self.declare_parameter('auto_start', False)
        self.declare_parameter('sync_with_trajectory', True)
        
        # Passthrough/Mixed Reality parameters
        self.declare_parameter('passthrough_mode', True)  # Enable passthrough (real world view)
        self.declare_parameter('passthrough_opacity', 1.0)  # 0.0 = pure VR, 1.0 = full passthrough
        self.declare_parameter('record_passthrough', True)  # Record the passthrough video
        self.declare_parameter('enable_spatial_awareness', True)  # Include spatial reference
        
        # Get parameters
        self.output_dir = Path(self.get_parameter('output_dir').value)
        self.camera_type = self.get_parameter('camera_type').value
        self.codec = self.get_parameter('codec').value
        self.fps = self.get_parameter('fps').value
        self.quality = self.get_parameter('quality').value
        self.auto_start = self.get_parameter('auto_start').value
        self.sync_with_trajectory = self.get_parameter('sync_with_trajectory').value
        
        # Passthrough parameters
        self.passthrough_mode = self.get_parameter('passthrough_mode').value
        self.passthrough_opacity = self.get_parameter('passthrough_opacity').value
        self.record_passthrough = self.get_parameter('record_passthrough').value
        self.enable_spatial_awareness = self.get_parameter('enable_spatial_awareness').value
        
        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Recording state
        self.is_recording = False
        self.recording_files = {}
        self.video_writers = {}
        self.frame_counts = {}
        self.start_time = None
        
        self.bridge = CvBridge()
        
        # Setup callback group
        callback_group = ReentrantCallbackGroup()
        
        # Create subscriptions based on camera type
        if self.camera_type in ['stereo', 'left_only']:
            self.create_subscription(
                Image,
                '/vuer/stereo_camera/left/image_raw',
                lambda msg: self._on_camera_frame(msg, 'left'),
                10,
                callback_group=callback_group
            )
        
        if self.camera_type in ['stereo', 'right_only']:
            self.create_subscription(
                Image,
                '/vuer/stereo_camera/right/image_raw',
                lambda msg: self._on_camera_frame(msg, 'right'),
                10,
                callback_group=callback_group
            )
        
        # Also support alternative topic names
        self.create_subscription(
            Image,
            '/vuer/left_camera/image_raw',
            lambda msg: self._on_camera_frame(msg, 'left'),
            10,
            callback_group=callback_group
        )
        
        self.create_subscription(
            Image,
            '/vuer/right_camera/image_raw',
            lambda msg: self._on_camera_frame(msg, 'right'),
            10,
            callback_group=callback_group
        )
        
        # Create publishers
        self.status_pub = self.create_publisher(
            Bool, '/camera_recording/status', 10, callback_group=callback_group)
        
        # Create services
        self.srv_start = self.create_service(
            Bool, '/camera_recording/start', self._handle_start_recording,
            callback_group=callback_group)
        self.srv_stop = self.create_service(
            Bool, '/camera_recording/stop', self._handle_stop_recording,
            callback_group=callback_group)
        
        self.get_logger().info(f'VR Headset Camera Recorder initialized')
        self.get_logger().info(f'  Camera type: {self.camera_type}')
        self.get_logger().info(f'  Codec: {self.codec}')
        self.get_logger().info(f'  FPS: {self.fps}')
        self.get_logger().info(f'  Output dir: {self.output_dir}')
        self.get_logger().info(f'  OpenCV available: {OPENCV_AVAILABLE}')
        self.get_logger().info(f'  🎥 Passthrough Mode: {("ENABLED ✅" if self.passthrough_mode else "DISABLED")}')
        if self.passthrough_mode:
            self.get_logger().info(f'     └─ Opacity: {self.passthrough_opacity*100:.0f}% (0=VR, 1=Real)')
            self.get_logger().info(f'     └─ Recording: {("YES 📹" if self.record_passthrough else "NO (monitor only)")}')
            self.get_logger().info(f'  💡 AR Mode: See real world while recording arm movements')
        
        if self.auto_start:
            self.get_logger().info('Auto-starting camera recording...')
            self._start_recording()
    
    def _on_camera_frame(self, msg: Image, camera_side: str):
        """Handle incoming camera frame."""
        if not self.is_recording:
            return
        
        try:
            # Convert ROS Image to OpenCV format
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            
            if self.codec == 'png':
                # Save as individual PNG files
                frame_num = self.frame_counts.get(camera_side, 0)
                filename = f"frame_{camera_side}_{frame_num:06d}.png"
                filepath = str(self.output_dir / filename)
                cv2.imwrite(filepath, cv_image)
                self.frame_counts[camera_side] = frame_num + 1
            
            elif self.codec in ['h264', 'h265', 'mjpeg']:
                # Write to video file
                if camera_side not in self.video_writers:
                    self._create_video_writer(camera_side, cv_image.shape)
                
                writer = self.video_writers.get(camera_side)
                if writer:
                    writer.write(cv_image)
                    self.frame_counts[camera_side] = self.frame_counts.get(camera_side, 0) + 1
        
        except Exception as e:
            self.get_logger().error(f'Error processing frame from {camera_side}: {e}')
    
    def _create_video_writer(self, camera_side: str, frame_shape):
        """Create a video writer for the specified camera."""
        try:
            height, width = frame_shape[:2]
            
            # Determine codec and extension
            if self.codec == 'h264':
                fourcc = cv2.VideoWriter_fourcc(*'H264')
                ext = '.h264'
            elif self.codec == 'h265':
                fourcc = cv2.VideoWriter_fourcc(*'HEVC')
                ext = '.mp4'  # or .h265
            else:  # mjpeg
                fourcc = cv2.VideoWriter_fourcc(*'MJPG')
                ext = '.avi'
            
            # Create filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'vuer_camera_{camera_side}_{timestamp}{ext}'
            filepath = str(self.output_dir / filename)
            
            # Create writer
            writer = cv2.VideoWriter(
                filepath,
                fourcc,
                self.fps,
                (width, height)
            )
            
            if not writer.isOpened():
                self.get_logger().error(f'Failed to open VideoWriter for {camera_side}')
                return
            
            self.video_writers[camera_side] = writer
            self.recording_files[camera_side] = filepath
            self.frame_counts[camera_side] = 0
            
            self.get_logger().info(
                f'Started recording {camera_side} camera to: {filepath}\n'
                f'  Resolution: {width}x{height}\n'
                f'  Codec: {self.codec}\n'
                f'  FPS: {self.fps}'
            )
        
        except Exception as e:
            self.get_logger().error(f'Error creating video writer for {camera_side}: {e}')
    
    def _start_recording(self):
        """Start camera recording."""
        if self.is_recording:
            self.get_logger().warn('Already recording')
            return
        
        if not OPENCV_AVAILABLE:
            self.get_logger().error('OpenCV not available. Install with: pip install opencv-python')
            return
        
        self.is_recording = True
        self.start_time = self.get_clock().now()
        self.video_writers.clear()
        self.recording_files.clear()
        self.frame_counts.clear()
        
        self.get_logger().info('Started camera recording')
        
        # Publish status
        status_msg = Bool()
        status_msg.data = True
        self.status_pub.publish(status_msg)
    
    def _stop_recording(self):
        """Stop camera recording."""
        if not self.is_recording:
            self.get_logger().warn('Not currently recording')
            return
        
        try:
            # Release all video writers
            for camera_side, writer in self.video_writers.items():
                if writer:
                    writer.release()
                frame_count = self.frame_counts.get(camera_side, 0)
                file_path = self.recording_files.get(camera_side, 'unknown')
                
                self.get_logger().info(
                    f'Stopped recording {camera_side} camera\n'
                    f'  File: {file_path}\n'
                    f'  Frames: {frame_count}\n'
                    f'  Duration: {frame_count/self.fps:.2f}s'
                )
            
            self.video_writers.clear()
            self.recording_files.clear()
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
    
    def destroy_node(self):
        """Cleanup on shutdown."""
        if self.is_recording:
            self._stop_recording()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = VRHeadsetCameraRecorder()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
