# ROBOTIS Vuer Application - Detailed Codebase Analysis

**Repository:** https://github.com/ROBOTIS-GIT/robotis_applications  
**Package:** `robotis_vuer`  
**Version:** 0.1.2 (as of 2026-05-22)  
**Last Updated:** June 9, 2026

---

## 1. Application Overview

ROBOTIS Vuer is a VR teleoperation and visualization system that enables interaction with ROBOTIS robots using **Meta Quest 3** headsets. It provides:

- **3D Visualization** via WebXR on Meta Quest 3 headset
- **Real-time Hand Tracking** and gesture recognition
- **Body Tracking** for full-body teleoperation
- **Motion Controller Support** (for SG2 model)
- **Live Camera Streaming** (stereo images as VR background)
- **ROS 2 Integration** for robot control and data flow

### Stack Architecture

```
Meta Quest 3 (WebXR Client)
    ↓ (HTTPS/WSS)
Vuer Server (Python v0.1.6-robotis)
    ↓ (WebSocket Events)
ROS 2 Nodes (VRTrajectoryPublisher)
    ↓
Robot Control (Joint Trajectories, Cmd Vel, etc.)
```

---

## 2. Main Application Structure

### 2.1 Directory Layout

```
robotis_vuer/
├── robotis_vuer/                    # Main package source
│   ├── vr_publisher_sg2.py         # SG2 robot VR publisher (gripper/arm)
│   ├── vr_publisher_sh5.py         # SH5 robot VR publisher (humanoid/whole-body)
│   ├── vr_publisher_hx5.py         # HX5 robot VR publisher (hand tracking only)
│   ├── cert.pem                    # SSL certificate for Vuer server
│   └── key.pem                     # SSL key for Vuer server
├── launch/
│   └── vr.launch.py                # ROS 2 launch file (supports model arg)
├── test/
│   ├── test_flake8.py              # Code style testing
│   ├── test_copyright.py           # Copyright testing
│   └── test_pep257.py              # Docstring testing
├── package.xml                     # ROS 2 package metadata
├── setup.py                        # Python package setup
└── README.md                       # Documentation
```

### 2.2 Package Metadata

**Package Name:** `robotis_vuer`  
**Version:** 0.1.2  
**Build Type:** ament_python  
**License:** Apache License 2.0  
**Maintainer:** Pyo (pyo@robotis.com)  
**Authors:**
- Wonho Yun (ywh@robotis.com)
- Hyunwoo Nam (nhw@robotis.com)
- Yeonguk Kim (kyu@robotis.com)

### 2.3 Dependencies

**Runtime Dependencies:**
- `geometry_msgs` - Pose, Twist, Point messages
- `rclpy` - ROS 2 Python client library
- `sensor_msgs` - Joint state, compressed image messages
- `std_msgs` - Bool, Float32 messages
- `std_srvs` - Standard services
- `robotis_interfaces` - Custom ROBOTIS messages (HandJoints)
- `trajectory_msgs` - Joint trajectory commands
- `vuer` (v0.1.6-robotis) - VR framework (external, installed via pip)
- `scipy` - Rotation transformations
- `numpy` - Numerical operations
- `asyncio` - Async event loop
- `nest_asyncio` - Nested asyncio support

**Test Dependencies:**
- pytest
- ament_copyright, ament_flake8, ament_pep257

---

## 3. ROS 2 Node Structure

### 3.1 Node Class: VRTrajectoryPublisher

All three VR publishers (SG2, SH5, HX5) implement a class `VRTrajectoryPublisher(Node)` that extends `rclpy.node.Node`.

**Node Name:** `vr_trajectory_publisher`

#### Initialization Flow
1. Parse ROS 2 parameters for configuration
2. Setup Vuer server (HTTPS/WSS on port 8012)
3. Create ROS 2 publishers/subscribers
4. Start async event loop in separate thread
5. Register Vuer event handlers (HAND_MOVE, BODY_MOVE, CONTROLLER_MOVE)

#### Main Features
- **Threading Model:** Dual-threaded
  - Main thread: ROS 2 spin loop
  - Server thread: Vuer async event loop
- **Communication:** WebSocket (WSS) to Vuer server
- **Event Handlers:** Registered via `self.vuer.add_handler('EVENT_NAME')(callback)`

---

## 4. Data Flow and Event Handling

### 4.1 Vuer Events

#### HAND_MOVE Event
- **Trigger:** Hand tracking data from Quest 3
- **Data:** 400-element array per hand (20 joint positions × 3 coordinates)
- **Callback:** `on_hand_move(event, session)`
- **Processing:**
  - Extract left/right hand pose arrays
  - Store in `self.left_hand_data` / `self.right_hand_data`
  - Process hand joint transformations
  - Publish HandJoints messages
  - Publish wrist pose targets (PoseStamped)

#### BODY_MOVE Event (SH5, SG2)
- **Trigger:** Full-body tracking (requires SH5/SG2 models)
- **Data:** Flat array of 16×8=128 floats (XRBodyJoint transforms)
- **Callback:** `on_body_tracking_move(event, session)`
- **Processing:**
  - Extract 4×4 transformation matrices for body joints
  - Update head transform (primary reference frame)
  - Compute lift/base control signals
  - Publish joint trajectories (head, lift, arm poses)
  - Publish cmd_vel for base navigation

#### CONTROLLER_MOVE Event (SG2)
- **Trigger:** Meta Quest controller input
- **Data:** Squeeze values, trigger values, thumbstick position, button states
- **Callback:** `on_controller_move(event, session)`
- **Processing:**
  - Extract trigger/squeeze for gripper control
  - Process thumbstick for lift/head/base joystick
  - Publish gripper joint trajectories
  - Publish lift/head commands

### 4.2 ROS 2 Subscriptions

**Incoming Data:**

| Topic | Message Type | Purpose |
|-------|--------------|---------|
| `/joint_states` | `sensor_msgs/JointState` | Current robot joint positions (SG2/SH5) |
| `/odom` | `nav_msgs/Odometry` | Robot odometry for base control reference (SH5) |
| `/vr/reactivate` | `std_msgs/Bool` | External VR publishing enable/disable |
| `/zed/zed_node/left/image_rect_color/compressed` | `sensor_msgs/CompressedImage` | Left stereo camera (optional, SH5) |
| `/zed/zed_node/right/image_rect_color/compressed` | `sensor_msgs/CompressedImage` | Right stereo camera (optional, SH5) |

### 4.3 ROS 2 Publications

**Outgoing Data (SG2 Model):**

| Topic | Message Type | Description |
|-------|--------------|-------------|
| `/left_hand/hand_joint_pos` | `robotis_interfaces/HandJoints` | Left hand 21-joint positions |
| `/right_hand/hand_joint_pos` | `robotis_interfaces/HandJoints` | Right hand 21-joint positions |
| `/l_elbow_pose` | `geometry_msgs/PoseStamped` | Left elbow tracking pose |
| `/r_elbow_pose` | `geometry_msgs/PoseStamped` | Right elbow tracking pose |
| `/l_shoulder_pose` | `geometry_msgs/PoseStamped` | Left shoulder tracking pose |
| `/r_shoulder_pose` | `geometry_msgs/PoseStamped` | Right shoulder tracking pose |
| `/leader/joint_trajectory_command_broadcaster_left_hand/joint_trajectory` | `trajectory_msgs/JointTrajectory` | Left hand joint commands |
| `/leader/joint_trajectory_command_broadcaster_right_hand/joint_trajectory` | `trajectory_msgs/JointTrajectory` | Right hand joint commands |
| `/leader/joystick_controller_left/joint_trajectory` | `trajectory_msgs/JointTrajectory` | Head/gripper control |
| `/leader/joystick_controller_right/joint_trajectory` | `trajectory_msgs/JointTrajectory` | Lift/gripper control |
| `/left_squeeze_value` | `std_msgs/Float32` | Left controller squeeze (0-1) |
| `/right_squeeze_value` | `std_msgs/Float32` | Right controller squeeze (0-1) |
| `/left_gripper_trajectory` | `trajectory_msgs/JointTrajectory` | Left gripper joint trajectory |
| `/right_gripper_trajectory` | `trajectory_msgs/JointTrajectory` | Right gripper joint trajectory |
| `/cmd_vel` | `geometry_msgs/Twist` | Base navigation velocity |
| `/reactivate` | `std_msgs/Bool` | VR publishing state toggle (sync notification) |

**Outgoing Data (SH5 Model - Additional):**

| Topic | Message Type | Description |
|-------|--------------|-------------|
| `/l_wrist_rviz_pose` | `geometry_msgs/PoseStamped` | Left wrist target pose |
| `/r_wrist_rviz_pose` | `geometry_msgs/PoseStamped` | Right wrist target pose |
| `/l_shoulder_pose` | `geometry_msgs/PoseStamped` | Left shoulder pose (body tracking) |
| `/r_shoulder_pose` | `geometry_msgs/PoseStamped` | Right shoulder pose (body tracking) |
| `/vr_camera_goal` | `geometry_msgs/PoseStamped` | VR headset goal pose (for base control debug) |
| `/base_divergence` | `std_msgs/Bool` | Base divergence detection (debug mode) |

**Outgoing Data (HX5 Model):**

| Topic | Message Type | Description |
|-------|--------------|-------------|
| `/left_hand/hand_joint_pos` | `robotis_interfaces/HandJoints` | Left hand 21-joint positions |
| `/right_hand/hand_joint_pos` | `robotis_interfaces/HandJoints` | Right hand 21-joint positions |

---

## 5. Key Python Files and Implementation Details

### 5.1 VR Publisher SG2 (vr_publisher_sg2.py)

**Robot Type:** SG2 (Gripper/Arm Robot)  
**Supported Events:** BODY_MOVE, CONTROLLER_MOVE  
**Features:**
- Controller-relative hand/arm pose tracking
- Gripper trigger control
- Lift and head joint control via thumbstick
- Base navigation via controller (optional)

**Key Methods:**
- `on_body_tracking_move()` - Process body tracking, update head transform
- `on_controller_move()` - Process controller input (triggers, squeeze, thumbstick)
- `transform_and_publish_pose()` - Convert head-relative pose to base_link frame
- `get_body_joint_matrix_from_flat()` - Extract 4×4 transform from flat array
- `calibrate_trigger()` - Convert trigger input to gripper position

**Configuration Parameters:**
- `stream_fps` - Publishing frame rate (default: 30)
- `enable_gripper_control` - Enable gripper command publishing
- `left_gripper_max_position`, `right_gripper_max_position` - Gripper joint limits
- `trigger_deadzone_*` - Trigger calibration deadzone
- `enable_arm_control` - Enable arm pose publishing
- `left_stick_swap_xy`, `right_stick_swap_xy` - Joystick axis swapping
- `vr_publishing_enabled` - Initial state (default: False)

**Data Recording:** No explicit recording. Data must be captured via ROS 2 bag recording external to this node.

---

### 5.2 VR Publisher SH5 (vr_publisher_sh5.py)

**Robot Type:** SH5 (Humanoid/Whole-Body Robot)  
**Supported Events:** HAND_MOVE, BODY_MOVE  
**Features:**
- Full-body teleoperation (head, arms, base, lift)
- Hand gesture recognition (pinch + squeeze toggle for 3 seconds)
- VR headset background image streaming
- Base control via head position tracking
- Lift control via head height tracking
- Elbow and shoulder pose tracking

**Key Methods:**
- `on_hand_move()` - Store hand data (processed in on_body_tracking_move)
- `on_body_tracking_move()` - Main teleoperation loop
  - Update head transform
  - Compute lift command (low-pass filtered, velocity-limited)
  - Compute base cmd_vel (P control from head position error vs odom)
  - Process hands for arm poses
  - Track body joint poses (elbow, shoulder)
- `process_hand_joints()` - Retarget hand data to arm frame
- `publish_relative_pose()` - Transform and publish pose with offsets
- `_update_gesture_toggle()` - Manage gesture-based VR enable/disable
- `send_latest_images()` - Timer callback for stereo image streaming

**Configuration Parameters:**
- `enable_lift_publishing` - Enable lift joint control (default: False)
- `enable_head_publishing` - Enable head joint control (default: False)
- `enable_base_publishing` - Enable base navigation (default: False)
- `enable_vr_image` - Enable stereo image streaming (default: False)
- `base_linear_kp`, `base_angular_kp` - Base P control gains
- `base_linear_deadzone`, `base_angular_deadzone` - Base control deadzones
- `base_max_linear_velocity`, `base_max_angular_velocity` - Velocity limits
- `lift_low_pass_alpha` - Low-pass filter coefficient for lift (0-1)
- `max_lift_velocity` - Max lift velocity (m/s)
- `hand_pose_is_head_relative` - Whether hand poses are head-relative (default: True)
- `vr_image_fps` - Stereo image publishing rate
- `*_offset_*` - XYZ offsets for wrist, elbow, shoulder (per side)
- `vr_publishing_enabled` - Initial state (default: False)
- `gesture_pinch_threshold`, `gesture_squeeze_threshold` - Hand gesture thresholds

**Hand Data Processing:**
- 400-element array = 20 joints × (x, y, z)
- Each joint processed for 3D position relative to head
- Low-pass filtering applied
- Retargeting to arm coordinate frame
- Wrist pose extracted and published as PoseStamped

**Data Recording:** No explicit recording. Camera images are published as CompressedImage but not recorded to disk.

---

### 5.3 VR Publisher HX5 (vr_publisher_hx5.py)

**Robot Type:** HX5 (Hand-Only Robot)  
**Supported Events:** HAND_MOVE  
**Features:**
- Simple hand tracking and joint publishing
- No body tracking or gripper control
- Minimal configuration

**Key Methods:**
- `on_hand_move()` - Process both hands
- `process_hand_joints()` - Retarget hand data, publish HandJoints
- `_set_vr_publishing_enabled()` - Enable/disable VR publishing

**Configuration Parameters:**
- `hand_pose_is_head_relative` - Whether poses are head-relative (default: True)
- `vr_publishing_enabled` - Initial state (default: False)

---

## 6. Coordinate Frame Transformations

### 6.1 VR Coordinate Frame

**VR Frame Convention (Vuer):**
```
+X: Down (gravity direction)
+Y: Forward
+Z: Right
```

**ROS Frame Convention:**
```
+X: Forward
+Y: Left
+Z: Up
```

### 6.2 Transformation Matrices

**SH5 Example (from vr_publisher_sh5.py):**
```python
# Head tracking matrix (4x4): from VR to camera frame
BODY_HEAD_TO_ROS_POSITION = np.array([
    [0.0, 1.0, 0.0],   # ROS X = head +Y
    [0.0, 0.0, -1.0],  # ROS Y = -head Z
    [-1.0, 0.0, 0.0],  # ROS Z = -head X
], dtype=np.float64)

# VR to ROS transformation
vr_to_ros_matrix = np.array([
    [0.0, 0.0, -1.0],
    [-1.0, 0.0, 0.0],
    [0.0, 1.0, 0.0]
])

# Base offset (ZED camera to base_link)
zedm_to_base_offset = np.array([0.04..., 0.0, -1.43...])
```

### 6.3 Reference Frame Management

- **Head Transform (`head_transform_matrix`)**: 4×4 matrix from VR to ROS frame
- **Head Inverse (`head_inverse_matrix`)**: `np.linalg.inv(head_transform_matrix)`
- **Hand Poses**: Initially head-relative, transformed to base_link via head inverse
- **Body Poses**: Head-relative elbow/shoulder transforms
- **Odometry Reference**: Initial base pose captured on first VR data

---

## 7. Data Handling and Processing

### 7.1 Hand Joint Processing

**Input:** 400-element array (20 joints × 3 floats)

**Processing Steps:**
1. Validate array shape and NaN/inf values
2. Extract world/relative positions
3. Apply low-pass filter (alpha = 0.5-0.9)
4. Transform to base frame via head inverse
5. Retarget to URDF hand frame (rotation matrix)
6. Publish as `HandJoints` message (21 Point32 per joint)

**HandJoints Message:**
```python
header.stamp = now()
header.frame_id = ''
joints = [Point32(x, y, z) for each of 21 joints]
```

### 7.2 Body Pose Processing

**Input:** Flat 128-element array (8 XRBodyJoint transforms × 4×4 matrices)

**Joint Indices:**
```
0: hips
6: head (primary reference)
8: left-scapula (left shoulder)
10: left-arm-lower (left elbow)
13: right-scapula (right shoulder)
15: right-arm-lower (right elbow)
```

**Processing:**
1. Reshape to 4×4 transformation matrices
2. Validate (check determinant ≠ 0, all finite)
3. Extract position and quaternion
4. Apply low-pass filter (alpha = 0.5)
5. Apply spike limiting (max angle change in degrees)
6. Publish as PoseStamped

### 7.3 Image Streaming (SH5)

**Features:**
- Stereo image streaming to VR headset as background
- CompressedImage format (JPEG)
- Left/right image publishing at configurable FPS
- Async update via `update_vuer_background()` method

**Configuration:**
- `vr_image_left_topic` - Default: `/zed/zed_node/left/image_rect_color/compressed`
- `vr_image_right_topic` - Default: `/zed/zed_node/right/image_rect_color/compressed`
- `vr_image_fps` - Default: 10 Hz

**No Recording:** Images are streamed only, not recorded to disk by this node.

---

## 8. Recording and Data Persistence

### 8.1 Current Recording Implementation

**Status:** NO built-in MCAP or rosbag recording functionality

The application currently:
- ✅ **Publishes all data to ROS 2 topics** - Can be recorded externally
- ✅ **Streams images to VR headset** - Not persisted
- ❌ **No MCAP integration**
- ❌ **No rosbag recording integration**
- ❌ **No data logging to disk**

### 8.2 How to Record Data Externally

**Option 1: ROS 2 Rosbag 2**
```bash
# Record all topics
ros2 bag record -a

# Record specific topics
ros2 bag record /left_hand/hand_joint_pos /right_hand/hand_joint_pos /cmd_vel /odom

# Record with MCAP format (ROS 2 Humble+)
ros2 bag record -a -o my_session.mcap
```

**Option 2: ROS 2 Rosbag 2 with Compression**
```bash
ros2 bag record -a \
  --storage-config-file storage_config.yaml
```

**Option 3: Custom Node Integration**
Would need to:
1. Subscribe to all relevant topics
2. Implement MCAP writer (via `mcap-python` package)
3. Buffer data with timestamps
4. Write to disk on trigger/interval

---

## 9. Launch System

### 9.1 Launch File (launch/vr.launch.py)

```python
#!/usr/bin/env python3

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node

def generate_launch_description():
    model_arg = DeclareLaunchArgument(
        'model',
        default_value='sh5',
        description='VR model to run: hx5, sg2, or sh5',
    )
    
    model = LaunchConfiguration('model')
    
    # Conditional nodes for each model
    sg2_node = Node(
        package='robotis_vuer',
        executable='vr_publisher_sg2',
        name='vr_publisher_sg2',
        output='screen',
        emulate_tty=True,
        condition=IfCondition(
            PythonExpression(["'true' if '", model, "' == 'sg2' else 'false'"])
        ),
    )
    
    sh5_node = Node(
        package='robotis_vuer',
        executable='vr_publisher_sh5',
        name='vr_publisher_sh5',
        output='screen',
        emulate_tty=True,
        condition=IfCondition(
            PythonExpression(["'true' if '", model, "' == 'sh5' else 'false'"])
        ),
    )
    
    hx5_node = Node(
        package='robotis_vuer',
        executable='vr_publisher_hx5',
        name='vr_publisher_hx5',
        output='screen',
        emulate_tty=True,
        condition=IfCondition(
            PythonExpression(["'true' if '", model, "' == 'hx5' else 'false'"])
        ),
    )
    
    return LaunchDescription([
        model_arg,
        sg2_node,
        sh5_node,
        hx5_node,
    ])
```

### 9.2 Launch Commands

```bash
# SH5 (default, humanoid whole-body)
ros2 launch robotis_vuer vr.launch.py model:=sh5

# SG2 (gripper/arm)
ros2 launch robotis_vuer vr.launch.py model:=sg2

# HX5 (hand-only)
ros2 launch robotis_vuer vr.launch.py model:=hx5

# Shortcut (if alias configured)
vr model:=sh5
```

---

## 10. Entry Points and Execution

### 10.1 Console Scripts (setup.py)

```python
entry_points={
    'console_scripts': [
        'vr_publisher_hx5 = robotis_vuer.vr_publisher_hx5:main',
        'vr_publisher_sg2 = robotis_vuer.vr_publisher_sg2:main',
        'vr_publisher_sh5 = robotis_vuer.vr_publisher_sh5:main',
    ],
},
```

### 10.2 Main Function Pattern

Each publisher implements:
```python
def main(args=None):
    rclpy.init(args=args)
    node = VRTrajectoryPublisher()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            node.destroy_node()
        except Exception:
            pass
        try:
            if rclpy.ok():
                rclpy.shutdown()
        except Exception:
            pass

if __name__ == '__main__':
    main()
```

### 10.3 Direct Execution

```bash
# Via launch file
ros2 launch robotis_vuer vr.launch.py

# Via console script
vr_publisher_sh5

# Via Python module
python3 -m robotis_vuer.vr_publisher_sh5
```

---

## 11. Configuration and Parameters

### 11.1 ROS 2 Parameter Declaration Pattern

```python
self.declare_parameter('parameter_name', default_value)
value = self.get_parameter('parameter_name').get_parameter_value().type_value
```

### 11.2 QoS Settings

All publishers use:
```python
QoSProfile(
    reliability=ReliabilityPolicy.BEST_EFFORT,
    history=HistoryPolicy.KEEP_LAST,
    depth=1,
)
```
- **BEST_EFFORT:** May lose samples
- **KEEP_LAST depth=1:** Only latest message buffered
- **Purpose:** Low-latency, best for real-time teleoperation

### 11.3 Vuer Server Configuration

```python
self.vuer = Vuer(
    host='0.0.0.0',           # Bind to all interfaces
    port=8012,                # WebSocket port
    cert=cert_file,           # SSL certificate
    key=key_file,             # SSL private key
    ws=ws_url,                # WebSocket URL format
    queries={'grid': False, 'reconnect': True},
    queue_len=3               # Event queue length
)
```

---

## 12. Async Event Loop Architecture

### 12.1 Threading Model

```
Main Thread (ROS 2 Spin)
    ├── rclpy.spin(node)          # Handles subscriptions
    └── ROS 2 timer callbacks (send_latest_images, log_status)

Server Thread (Vuer Async)
    ├── asyncio.new_event_loop()
    ├── self.vuer.spawn(start=True)(main_hand_tracking)
    ├── HAND_MOVE events → on_hand_move()
    ├── BODY_MOVE events → on_body_tracking_move()
    └── CONTROLLER_MOVE events → on_controller_move()
```

### 12.2 Bridging Sync/Async

```python
# Async call from ROS 2 thread
asyncio.run_coroutine_threadsafe(
    self.update_vuer_background(img_bytes, key='bg_left', layer=1),
    self.loop,
)
```

### 12.3 Event Handler Pattern

```python
# Register handler in __init__
self.vuer.add_handler('HAND_MOVE')(self.on_hand_move)

# Handler implementation
async def on_hand_move(self, event, session):
    # Process event.value
    # Call ROS 2 publishers via rclpy
    if rclpy.ok():
        self.publisher.publish(msg)
```

---

## 13. Sensor Data Handling

### 13.1 Hand Data

**Input Format:** 400 floats (20 joints × 3 coordinates)

**Joints Tracked (20):**
1. Wrist (root)
2-5. Thumb
6-9. Index
10-13. Middle
14-17. Ring
18-20. Little

**Output:** HandJoints message with 21 Point32 values (includes wrist at origin)

### 13.2 Body Tracking Data

**Input Format:** 128 floats (8 joints × 16 floats per 4×4 matrix)

**Tracked Body Joints:**
- Head (orientation only, position from VR headset)
- Left/right shoulder (scapula)
- Left/right elbow (arm-lower)

**Output:** Individual PoseStamped messages per joint

### 13.3 Controller Data

**Input Format:** Dictionary with states for each controller

**Fields:**
- `squeezeValue` (0-1) - Grip strength
- `triggerValue` (0-1) - Trigger pull
- `thumbstickValue` [x, y] - Joystick position
- Button states (A, B, X, Y)

**Processing:**
- Trigger → Gripper joint position
- Squeeze → Gripper confidence/state
- Thumbstick → Lift/head/base control (depending on configuration)

### 13.4 VR Headset Position

**Data:** Full 4×4 transformation matrix from body tracking

**Usage:**
- Head position → Base navigation goal (SH5)
- Head height → Lift control (SH5)
- Head orientation → Head joint angles
- All hand poses calculated relative to head

---

## 14. Logging and Debugging

### 14.1 Log Levels

Default: INFO
- Can be set via: `self.get_logger().set_level(rclpy.logging.LoggingSeverity.INFO)`

### 14.2 Periodic Logging

**Status Logger (every 3 seconds):**
```python
self.status_timer = self.create_timer(3.0, self.log_status)
```

**Hand Debug Logging (every N frames):**
```python
self.hand_log_counter += 1
if self.hand_log_counter % self.log_every_n == 0:
    self.get_logger().info(f'[HAND] ...')
```

### 14.3 Debug Topics (SH5 Optional)

Enable with parameter: `enable_base_debug_topics` = True

```python
if self.enable_base_debug_topics and rclpy.ok():
    self.vr_camera_goal_pub.publish(goal_msg)
    self.base_divergence_pub.publish(Bool(data=divergence_detected))
```

---

## 15. Known Limitations and Design Notes

### 15.1 No Recording

The application was **not designed for data recording**:
- No MCAP writer integration
- No rosbag 2 API integration
- No buffering mechanism for retrospective recording
- Camera images not saved to disk

### 15.2 Async Complexity

- Nested asyncio required (`nest_asyncio.apply()`)
- Manual thread/event loop management
- Potential race conditions if not careful with ROS 2 calls from async context

### 15.3 Coordinate Frame Dependencies

- Assumes specific robot URDF frames (base_link, camera_link, etc.)
- Hand poses are **head-relative by default** (parameter `hand_pose_is_head_relative`)
- Base control requires **odometry** topic to set initial reference

### 15.4 Image Streaming

- Only last received images buffered (no queue)
- Compression adds latency
- No automatic fallback if camera disconnects

---

## 16. Recent Changes (Changelog v0.1.2)

**Version 0.1.2 (2026-05-22):**
- Modified dockerfile to install updated vuer package

**Version 0.1.1 (2026-05-15):**
- Added override topic for enabling/disabling VR publishers (`/vr/reactivate`)

**Version 0.1.0 (2026-05-04):**
- Applied lift joystick deadzone and base joystick scaling
- Updated VR publishers to publish shoulder pose
- Modified VR publishers to synchronize timestamps of pose topics
- Fixed initial pose resetting logic for VR publishers
- Enable/disable SH5 VR publisher based on hand gestures

**Version 0.0.4 (2026-04-17):**
- Updated VR z offsets

**Version 0.0.3 (2026-04-13):**
- Add VR support for HX5

---

## 17. Docker Deployment

**Base Image:** ROS 2 Humble (Dockerfile provided)

**Key Setup Steps:**
1. Clone vuer repository (v0.1.6-robotis branch)
2. Install vuer with `pip3 install -e /root/vuer[all]`
3. Generate SSL certificates (cert.pem, key.pem)
4. Clone robotis_interfaces and robotis_applications
5. Build with colcon
6. Run via launch file

---

## 18. Summary: Data Flow Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Meta Quest 3                          │
│          WebXR Hand/Body Tracking                       │
└─────────────────────────────────────────────────────────┘
                         │
                    (HTTPS/WSS)
                         │
┌─────────────────────────────────────────────────────────┐
│                  Vuer Server                             │
│              (Python v0.1.6-robotis)                    │
│  Port: 8012, SSL: cert.pem/key.pem                      │
└─────────────────────────────────────────────────────────┘
                         │
              (WebSocket Events)
                         │
┌─────────────────────────────────────────────────────────┐
│        VRTrajectoryPublisher (ROS 2 Node)               │
│                                                         │
│  Async Event Loop       ROS 2 Spin Loop                │
│  ├─ on_hand_move()      ├─ Subscribe: /joint_states   │
│  ├─ on_body_move()      ├─ Subscribe: /odom           │
│  ├─ on_controller_move()├─ Publish: Hand poses        │
│  └─ send_images()       └─ Publish: Trajectories      │
└─────────────────────────────────────────────────────────┘
                         │
                  (ROS 2 Topics)
                         │
┌─────────────────────────────────────────────────────────┐
│          Robot Control & Sensors                         │
│  ├─ Arm controller                                      │
│  ├─ Gripper controller                                 │
│  ├─ Head controller                                    │
│  ├─ Lift controller                                    │
│  ├─ Base navigation                                    │
│  └─ Odometry/Joint state                              │
└─────────────────────────────────────────────────────────┘

Note: All published ROS 2 data CAN be recorded externally
      via ros2 bag record, but this package provides NO
      built-in recording mechanism.
```

---

## 19. File Structure Summary

| File | Purpose | Size (approx) |
|------|---------|---------------|
| vr_publisher_sh5.py | SH5 humanoid robot VR publisher | ~1900 lines |
| vr_publisher_sg2.py | SG2 gripper/arm VR publisher | ~1420 lines |
| vr_publisher_hx5.py | HX5 hand-only VR publisher | ~367 lines |
| launch/vr.launch.py | ROS 2 launch file | ~75 lines |
| setup.py | Python package setup | ~41 lines |
| package.xml | ROS 2 package metadata | ~32 lines |
| README.md | User documentation | ~200+ lines |

**Total Codebase:** ~3,500+ lines of Python

---

## 20. Key Takeaways for Integration

1. **No Built-in Recording** - External tooling required (rosbag 2, custom MCAP writer)
2. **Real-time Teleoperation** - Low-latency pub/sub with BEST_EFFORT QoS
3. **Multi-threaded** - Main ROS 2 spin + async Vuer event loop
4. **Flexible Robots** - Single codebase supports three robot models via conditional launch
5. **Configuration-Driven** - Most parameters exposed via ROS 2 parameter interface
6. **Coordinate Frame Aware** - Extensive transformation logic for VR↔ROS conversion
7. **Gesture Support** - SH5 supports hand gesture-based VR enable/disable toggle

