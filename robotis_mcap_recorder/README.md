# ROBOTIS MCAP Recorder for Vuer VR Application

Complete solution for recording dual-arm robot teleoperation data (arm trajectories, hand poses, VR headset camera feed) in MCAP format using the ROBOTIS Vuer application with Meta Quest 3 headset.

## Overview

This package adds professional data recording capabilities to the ROBOTIS Vuer VR teleoperation system. Record high-fidelity demonstrations for:
- **Imitation Learning**: Train models from human demonstrations
- **Motion Datasets**: Build datasets for trajectory prediction
- **Analysis**: Post-process and analyze VR teleoperation sessions
- **Debugging**: Troubleshoot complex tasks with complete data trails

### What Gets Recorded

**Trajectory Data (MCAP format)**:
- ✅ Left/Right hand joint positions (20 DOF per hand)
- ✅ Left/Right wrist poses (position + orientation)
- ✅ Left/Right shoulder poses  
- ✅ Arm joint trajectories (7-DOF dual arms)
- ✅ Gripper commands (force/position)
- ✅ Head pose and trajectory (humanoid models)
- ✅ Base velocity commands (mobile base)
- ✅ Lift trajectory commands (if applicable)
- ✅ VR reactivation signals (teleoperation enable/disable)

**Camera Data (MP4/AVI/PNG)**:
- ✅ Left stereo camera stream from Meta Quest 3
- ✅ Right stereo camera stream from Meta Quest 3
- ✅ Synchronized with trajectory data via ROS timestamps

## System Requirements

### Hardware
- **ROBOTIS AI Worker** or compatible robot (SG2, SH5, HX5)
- **Meta Quest 3** VR headset with hand tracking
- **Robot PC/ROS 2 system** (Ubuntu 22.04 recommended)
- **Network**: Wired Ethernet for low-latency WebSocket connection

### Software
- **ROS 2 Humble or newer**
- **Python 3.10+**
- **Vuer v0.1.6-robotis** (installed with robotis_vuer package)

## Installation

### 1. Install MCAP and Dependencies

```bash
# Install MCAP for Python
pip install mcap mcap-protobuf-support

# Install OpenCV for camera recording
pip install opencv-python

# Install cv_bridge and other dependencies
sudo apt-get install ros-humble-cv-bridge ros-humble-sensor-msgs
```

### 2. Clone and Build the Recorder Package

```bash
# Navigate to your ROS 2 workspace
cd ~/ros2_ws/src

# Clone the robotis_applications (if not already cloned)
git clone https://github.com/ROBOTIS-GIT/robotis_applications.git

# Clone or place robotis_mcap_recorder in your workspace
# (assuming you downloaded it to ws2)
cp -r ~/ws2/robotis_mcap_recorder .

# Build the package
cd ~/ros2_ws
colcon build --packages-select robotis_mcap_recorder
source install/setup.bash
```

### 3. Install Vuer and ROBOTIS Applications

```bash
cd ~/ros2_ws/src/robotis_applications
rosdep install -i --from-path . --rosdistro humble -y
colcon build --packages-select robotis_vuer
```

## Quick Start

### Method 1: Record with Vuer (Combined Launch)

```bash
# Terminal 1: Launch Vuer + Recording (SH5 humanoid model)
ros2 launch robotis_mcap_recorder vuer_with_recording.launch.py model:=sh5 auto_start:=true

# Your VR headset will connect and recording will start automatically
# Open Quest 3 browser and navigate to https://<robot-pc-ip>:8012
```

### Method 2: Record Separately (Recommended for Stability)

```bash
# Terminal 1: Launch Vuer (from robotis_vuer package)
ros2 launch robotis_vuer vr.launch.py model:=sh5

# Terminal 2: Launch Recording Nodes
ros2 launch robotis_mcap_recorder recorder_only.launch.py model:=sh5 auto_start:=false

# Terminal 3: Manually control recording via services
ros2 service call /recording/start std_srvs/srv/SetBool "data: true"
ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"
```

### Method 3: Manual Node Startup

```bash
# Terminal 1: Start Vuer
ros2 launch robotis_vuer vr.launch.py model:=sh5

# Terminal 2: Start MCAP trajectory recorder
ros2 run robotis_mcap_recorder vr_mcap_recorder \
  --ros-args \
  -p robot_model:=sh5 \
  -p output_dir:=/home/$USER/vuer_recordings \
  -p auto_start:=false

# Terminal 3: Start camera recorder (optional)
ros2 run robotis_mcap_recorder vr_headset_camera_recorder \
  --ros-args \
  -p camera_type:=stereo \
  -p codec:=h264 \
  -p auto_start:=false

# Terminal 4: Control recording
ros2 service call /recording/start std_srvs/srv/SetBool "data: true"
# ... perform your tasks ...
ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"
```

## Recording an Everyday Task

### Example: Pick and Place with Dual Arms

1. **Prepare the Workspace**
   ```bash
   # Create a task-specific recording directory
   mkdir -p ~/vuer_recordings/pick_and_place_$(date +%Y%m%d)
   
   # Launch Vuer + Recorders
   ros2 launch robotis_mcap_recorder vuer_with_recording.launch.py \
     model:=sh5 \
     output_dir:=~/vuer_recordings/pick_and_place_$(date +%Y%m%d) \
     auto_start:=false
   ```

2. **Connect VR Headset**
   - On Meta Quest 3, open the browser
   - Navigate to `https://<robot-pc-ip>:8012`
   - Wait for 3D scene to load in headset

3. **Start Recording**
   ```bash
   ros2 service call /recording/start std_srvs/srv/SetBool "data: true"
   ```

4. **Perform Task** (in VR with hand tracking)
   - Use your left hand to identify and grasp object A
   - Use your right hand to identify location B
   - Move object from A to B
   - Release and step back

5. **Stop Recording**
   ```bash
   ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"
   ```

6. **Check Results**
   ```bash
   ls -lh ~/vuer_recordings/pick_and_place_20240101/
   # You'll see:
   # - vuer_sh5_20240101_143022.mcap     (arm trajectories, hand poses)
   # - vuer_camera_left_20240101_143022.mp4   (left stereo camera)
   # - vuer_camera_right_20240101_143022.mp4  (right stereo camera)
   ```

## Understanding MCAP Files

### What's Inside

MCAP (Minimum Containers for Autonomous Driving) is a modern, efficient format for recording robotics data.

```
vuer_sh5_20240101_143022.mcap
├── /vuer/sh5/hand_joints_left       (every 30-60ms)
├── /vuer/sh5/hand_joints_right      
├── /vuer/sh5/pose_l_wrist           (every 10ms)
├── /vuer/sh5/pose_r_wrist           
├── /vuer/sh5/pose_l_shoulder        
├── /vuer/sh5/pose_r_shoulder        
├── /vuer/sh5/pose_head              
├── /vuer/sh5/trajectory_left_arm    (trajectory points)
├── /vuer/sh5/trajectory_right_arm   
├── /vuer/sh5/trajectory_left_gripper 
├── /vuer/sh5/trajectory_right_gripper
├── /vuer/sh5/base_velocity          (mobile base)
└── /vuer/sh5/reactivate             (enable/disable signals)
```

### Reading MCAP Files (Python)

```python
from mcap.reader import Reader

# Open and read MCAP file
with open('vuer_sh5_20240101_143022.mcap', 'rb') as f:
    reader = Reader(f)
    
    # Get all messages
    for schema, channel, message_index, message in reader.iter_messages():
        print(f"Topic: {channel.topic}")
        print(f"Timestamp: {message.log_time}")
        print(f"Data: {message.data}")  # JSON string, parse if needed

# Or iterate by topic
with open('vuer_sh5_20240101_143022.mcap', 'rb') as f:
    reader = Reader(f)
    for topic in ['/vuer/sh5/pose_l_wrist']:
        for schema, channel, message_index, message in reader.iter_messages(topics=[topic]):
            import json
            data = json.loads(message.data)
            print(f"Wrist pose: {data['position']}, {data['orientation']}")
```

### Extracting Trajectories to ROS bag format

(Optional) Convert MCAP to rosbag2 for compatibility:

```bash
# Using mcap CLI (if available)
mcap convert vuer_sh5_20240101_143022.mcap output.bag

# Or use Python script (see tools/mcap_to_rosbag.py)
python3 tools/mcap_to_rosbag.py vuer_sh5_20240101_143022.mcap output.bag
```

## Configuration Parameters

### VR MCAP Recorder Node

```yaml
# Launch with custom parameters
ros2 launch robotis_mcap_recorder recorder_only.launch.py \
  model:=sh5 \
  output_dir:=~/my_data \
  auto_start:=true

# Or set in launch file
vr_recorder_node = Node(
    package='robotis_mcap_recorder',
    executable='vr_mcap_recorder',
    parameters=[
        {'robot_model': 'sh5'},           # sh5, sg2, hx5
        {'output_dir': '/data/vuer'},     # Recording directory
        {'auto_start': False},             # Auto-start on launch
        {'buffer_size': 1000},             # Messages before flush to disk
    ]
)
```

### VR Headset Camera Recorder Node

```yaml
camera_recorder_node = Node(
    package='robotis_mcap_recorder',
    executable='vr_headset_camera_recorder',
    parameters=[
        {'camera_type': 'stereo'},   # stereo, left_only, right_only
        {'codec': 'h264'},           # h264, h265, mjpeg, png
        {'fps': 30},                 # Frames per second
        {'quality': 85},             # JPEG quality (for mjpeg/png)
        {'output_dir': '/data/vuer'},
        {'auto_start': False},
        {'sync_with_trajectory': True},  # Align timestamps
    ]
)
```

## Performance Tips

### Storage Requirements
- **Trajectory data**: ~5-20 MB per minute (SH5 model)
- **Camera data**: ~50-200 MB per minute (H.264 @ 1080p 30fps)
- **Total**: Plan for ~300 MB per minute for full dual-arm recording

### Optimization
```bash
# Use lower resolution or FPS for longer sessions
ros2 launch robotis_mcap_recorder recorder_only.launch.py \
  model:=sh5 \
  codec:=h265 \
  fps:=20  # Reduced from 30

# Or record trajectories only (no camera)
ros2 run robotis_mcap_recorder vr_mcap_recorder --ros-args -p robot_model:=sh5
# (skip vr_headset_camera_recorder)
```

### Network Optimization
- Use **wired Ethernet** (not WiFi) for consistent low-latency recording
- Monitor network with: `ros2 topic hz /vuer/*/trajectory_*`
- Ensure Vuer server is not overloaded: `top`, `nvidia-smi` (if GPU)

## Troubleshooting

### "MCAP not available" error

```bash
pip install --upgrade mcap
python3 -c "from mcap.writer import Writer; print('MCAP OK')"
```

### Camera recorder not receiving frames

Check if ROS topics are being published:
```bash
ros2 topic list | grep camera
ros2 topic hz /vuer/stereo_camera/left/image_raw
```

If no camera topics, check Vuer configuration in `robotis_vuer/launch/vr.launch.py`

### MCAP file is empty

1. Verify data is flowing to ROS topics:
   ```bash
   ros2 topic hz /vuer/*/pose_*
   ros2 topic echo /vuer/sh5/hand_joints_left
   ```

2. Check recording node is running:
   ```bash
   ros2 node list | grep recorder
   ```

3. Verify start/stop service calls work:
   ```bash
   ros2 service list | grep recording
   ```

### Low camera frame rate

1. Check camera stream in ROS:
   ```bash
   ros2 topic hz /vuer/stereo_camera/left/image_raw
   ```

2. Check for dropped frames:
   ```bash
   ros2 topic info /vuer/stereo_camera/left/image_raw
   ```

3. Reduce FPS or codec intensity:
   ```bash
   ros2 param set /vr_headset_camera_recorder fps 15
   ```

## Advanced Usage

### Recording Multiple Sessions

```bash
#!/bin/bash
# Record 5 pick-and-place demonstrations

for i in {1..5}; do
    echo "Recording demonstration $i..."
    ros2 service call /recording/start std_srvs/srv/SetBool "data: true"
    
    # Wait for human to perform task (60 seconds)
    sleep 60
    
    ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"
    
    # Wait before next recording
    sleep 5
done

echo "All recordings complete!"
ls -lh ~/vuer_recordings/
```

### Synchronizing Multi-Source Data

The MCAP recorder automatically timestamps all data using ROS clock (synchronized with Vuer server). For post-processing:

```python
import json
from pathlib import Path

# Load recorded trajectory data
mcap_file = 'vuer_sh5_20240101_143022.mcap'
video_left = 'vuer_camera_left_20240101_143022.mp4'
video_right = 'vuer_camera_right_20240101_143022.mp4'

# All timestamps are in ROS nanoseconds from message.log_time
# Video frames can be synced based on FPS and start time
```

## Examples

See `examples/` directory for:
- `basic_recording.py` - Simple recording control
- `playback_mcap.py` - Read and visualize MCAP data
- `extract_trajectories.py` - Convert to trajectory format
- `analyze_task.py` - Analyze recorded task performance

## References

- **ROBOTIS AI Worker Docs**: https://docs.robotis.com/docs/systems/aiworker/introduction
- **Vuer Documentation**: https://docs.vuer.ai/
- **MCAP Format**: https://mcap.dev/
- **ROS 2 Documentation**: https://docs.ros.org/

## Citation

If you use this recorder in your research, please cite:

```bibtex
@software{robotis_mcap_recorder,
  author = {ROBOTIS},
  title = {MCAP Recorder for ROBOTIS Vuer VR Application},
  year = {2024},
  url = {https://github.com/ROBOTIS-GIT/robotis_applications}
}
```

## License

Apache License 2.0 - See LICENSE file

## Support

For issues and questions:
1. Check ROBOTIS Documentation: https://docs.robotis.com/
2. Vuer GitHub Issues: https://github.com/vuer-ai/vuer/issues
3. ROBOTIS Applications Issues: https://github.com/ROBOTIS-GIT/robotis_applications/issues
