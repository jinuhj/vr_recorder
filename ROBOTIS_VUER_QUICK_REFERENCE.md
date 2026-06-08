# ROBOTIS Vuer - Quick Reference Guide

## Quick Launch Commands

```bash
# Default (SH5 - humanoid)
ros2 launch robotis_vuer vr.launch.py

# Specific models
ros2 launch robotis_vuer vr.launch.py model:=sh5    # Humanoid (full-body)
ros2 launch robotis_vuer vr.launch.py model:=sg2    # Gripper/arm
ros2 launch robotis_vuer vr.launch.py model:=hx5    # Hand tracking only

# Direct execution
vr_publisher_sh5
vr_publisher_sg2
vr_publisher_hx5
```

---

## Publishing Topics by Model

### SH5 (Humanoid/Whole-Body)
```
Hand & Arm:
  /left_hand/hand_joint_pos          (HandJoints)
  /right_hand/hand_joint_pos         (HandJoints)
  /l_wrist_rviz_pose                 (PoseStamped)
  /r_wrist_rviz_pose                 (PoseStamped)
  /l_shoulder_pose                   (PoseStamped)
  /r_shoulder_pose                   (PoseStamped)
  
Head & Body:
  /leader/joystick_controller_left/joint_trajectory   (JointTrajectory)
  
Lift & Base:
  /leader/joystick_controller_right/joint_trajectory  (JointTrajectory)
  /cmd_vel                           (Twist)
  
Control:
  /reactivate                        (Bool)
  
Debug (optional):
  /vr_camera_goal                    (PoseStamped)
  /base_divergence                   (Bool)
```

### SG2 (Gripper/Arm)
```
Hand & Arm:
  /left_hand/hand_joint_pos                           (HandJoints)
  /right_hand/hand_joint_pos                          (HandJoints)
  /l_elbow_pose                                       (PoseStamped)
  /r_elbow_pose                                       (PoseStamped)
  /l_shoulder_pose                                    (PoseStamped)
  /r_shoulder_pose                                    (PoseStamped)
  
Trajectories:
  /leader/joint_trajectory_command_broadcaster_left_hand/joint_trajectory
  /leader/joint_trajectory_command_broadcaster_right_hand/joint_trajectory
  /leader/joystick_controller_left/joint_trajectory   (head/gripper)
  /leader/joystick_controller_right/joint_trajectory  (lift/gripper)
  /left_gripper_trajectory                            (JointTrajectory)
  /right_gripper_trajectory                           (JointTrajectory)
  
Control:
  /left_squeeze_value                (Float32)
  /right_squeeze_value               (Float32)
  /cmd_vel                           (Twist)
  /reactivate                        (Bool)
```

### HX5 (Hand-Only)
```
Hand:
  /left_hand/hand_joint_pos          (HandJoints)
  /right_hand/hand_joint_pos         (HandJoints)
```

---

## Subscribing Topics

**Common to All Models:**
- `/vr/reactivate` (Bool) - External VR enable/disable

**SH5 Additional:**
- `/joint_states` (JointState) - Robot joint feedback
- `/odom` (Odometry) - Robot odometry for base control
- `/zed/zed_node/left/image_rect_color/compressed` (CompressedImage) - Left camera
- `/zed/zed_node/right/image_rect_color/compressed` (CompressedImage) - Right camera

**SG2 Additional:**
- `/joint_states` (JointState) - Robot joint feedback

---

## Key Parameters

### Common Parameters
```
stream_fps                    int     FPS for data publishing (default: 30)
vr_publishing_enabled         bool    Initial state (default: False)
hand_pose_is_head_relative    bool    Head-relative transformation (default: True)
```

### SH5-Specific Parameters
```
# Lift control
enable_lift_publishing        bool    (default: False)
lift_low_pass_alpha           float   Filter coefficient (default: 0.3)
max_lift_velocity             float   m/s (default: 0.07)

# Head control
enable_head_publishing        bool    (default: False)

# Base control
enable_base_publishing        bool    (default: False)
base_linear_kp               float   P gain (default: 1.7)
base_angular_kp              float   P gain (default: 2.0)
base_linear_deadzone         float   (default: 0.1)
base_angular_deadzone        float   (default: 0.05)
base_max_linear_velocity     float   m/s (default: 0.3)
base_max_angular_velocity    float   rad/s (default: 0.5)

# Camera/VR Image
enable_vr_image              bool    Stereo image streaming (default: False)
vr_image_fps                 float   Camera FPS (default: 10)
vr_image_left_topic          str     (default: /zed/zed_node/left/image_rect_color/compressed)
vr_image_right_topic         str     (default: /zed/zed_node/right/image_rect_color/compressed)

# Pose offsets (per side: left, right)
*_wrist_offset_x/y/z         float   Wrist offset
*_elbow_offset_x/y/z         float   Elbow offset
*_shoulder_offset_x/y/z      float   Shoulder offset

# Gesture control (SH5)
gesture_pinch_threshold      float   Hand pinch threshold
gesture_squeeze_threshold    float   Hand squeeze threshold
gesture_hold_duration_sec    float   Time to hold for toggle (default: 3.0)
```

### SG2-Specific Parameters
```
# Gripper control
enable_gripper_control       bool
left_gripper_max_position    float   Joint limit
right_gripper_max_position   float   Joint limit

# Trigger calibration
trigger_deadzone_*           float   Per-side deadzone
trigger_offset_*             float   Per-side offset
trigger_scale_*              float   Per-side scale

# Arm control
enable_arm_control           bool

# Joystick configuration
left_stick_swap_xy           bool    Swap thumbstick axes
right_stick_swap_xy          bool
```

---

## Event Handler Registration

```python
# In __init__
self.vuer.add_handler('HAND_MOVE')(self.on_hand_move)
self.vuer.add_handler('BODY_MOVE')(self.on_body_tracking_move)      # SH5, SG2 only
self.vuer.add_handler('CONTROLLER_MOVE')(self.on_controller_move)   # SG2 only

# Async callbacks receive (event, session)
# event.value = dict with data payload
```

---

## Data Structures

### Hand Data
- **Format:** 400-element array
- **Structure:** 20 joints × 3 coordinates (x, y, z)
- **Output:** HandJoints message (21 Point32 values)
- **Transforms:** Head-relative → base_link (default)

### Body Data
- **Format:** 128-element array (flat)
- **Structure:** 8 XRBodyJoint 4×4 matrices (row-major)
- **Key Joints:** Head(6), L-shoulder(8), L-elbow(10), R-shoulder(13), R-elbow(15)
- **Output:** Individual PoseStamped per joint
- **Validation:** Rejects degenerate matrices (det~0)

### Controller State
```python
{
    'leftState': {
        'squeezeValue': 0.0-1.0,
        'triggerValue': 0.0-1.0,
        'thumbstickValue': [x, y],
        'buttons': { 'A': bool, 'B': bool, 'X': bool, 'Y': bool }
    },
    'rightState': { ... }
}
```

---

## Recording Data Externally

Since this package has **NO built-in recording**:

```bash
# Record all topics
ros2 bag record -a

# Record specific topics
ros2 bag record \
  /left_hand/hand_joint_pos \
  /right_hand/hand_joint_pos \
  /l_wrist_rviz_pose \
  /r_wrist_rviz_pose \
  /cmd_vel \
  /odom

# With MCAP format (ROS 2 Humble+)
ros2 bag record -a -o my_session.mcap

# Play back
ros2 bag play my_session.mcap
```

---

## Architecture Overview

```
Thread 1: ROS 2 Spin Loop
├─ Subscriptions (joint_states, odom, reactivate, images)
├─ Timers (status logging, image sending)
└─ Publishing to ROS 2 topics

Thread 2: Vuer Async Event Loop
├─ on_hand_move() → store hand data
├─ on_body_tracking_move() → main teleoperation loop
├─ on_controller_move() → gripper/joystick input
└─ WebSocket communication with Quest 3

Shared State:
├─ hand_transform_matrix (head reference)
├─ left_hand_data, right_hand_data
├─ current_odom
└─ VR publishing enabled flag
```

---

## Coordinate Frames

**VR (Vuer):** X=down, Y=forward, Z=right  
**ROS:** X=forward, Y=left, Z=up  
**Primary Reference:** Head transformation matrix (4×4)  
**Hand Poses:** Head-relative by default  
**Base Navigation:** Odometry-relative position tracking  

---

## Most Important Files

1. **vr_publisher_sh5.py** (~1900 lines) - Main humanoid implementation
2. **vr_publisher_sg2.py** (~1420 lines) - Gripper/arm variant
3. **vr_publisher_hx5.py** (~367 lines) - Hand-only variant
4. **launch/vr.launch.py** - Entry point configuration

---

## Common Issues & Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| No hand data | hand_pose_is_head_relative mismatch | Check parameter matches URDF setup |
| Base divergence | Odometry jumped | Recalibrate initial pose |
| Image latency | Camera topics slow | Increase vr_image_fps or reduce resolution |
| VR not publishing | vr_publishing_enabled=False | Set via /vr/reactivate topic or gesture |
| Async errors | Race condition | Ensure rclpy.ok() check in async context |

---

## Entry Point Mapping

```
Launch:
  ros2 launch robotis_vuer vr.launch.py model=sh5
    ↓
  Loads: robotis_vuer.vr_publisher_sh5:main
    ↓
  VRTrajectoryPublisher.__init__()
    ├─ Setup Vuer server (port 8012)
    ├─ Register event handlers
    ├─ Create ROS 2 pub/sub
    └─ Start async event loop in thread
    ↓
  rclpy.spin(node)
    ├─ Process subscriptions
    ├─ Timer callbacks
    └─ Block until shutdown

  Interrupt (Ctrl+C):
    ├─ Destroy node
    ├─ Shutdown Vuer server
    └─ Exit
```

