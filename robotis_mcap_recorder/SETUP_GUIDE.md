# ROBOTIS MCAP Recorder - Complete Setup Guide

This guide walks through everything needed to record dual-arm VR teleoperation data in MCAP format using the ROBOTIS Vuer application.

## Prerequisites

- **ROBOTIS AI Worker** robot system (or compatible: SG2, SH5, HX5)
- **Meta Quest 3** VR headset
- **Ubuntu 22.04** with ROS 2 Humble
- **Python 3.10+**
- **Network connectivity**: Wired Ethernet recommended

## Step 1: Install ROS 2 Humble (if not already installed)

```bash
# Add ROS 2 repository
sudo apt-get update
sudo apt-get install curl gnupg2 lsb-release ubuntu-keyring
curl -sSL https://repo.ros2.org/ros.key | sudo apt-key add -
echo "deb [arch=$(dpkg --print-architecture)] http://repo.ros2.org/ubuntu $(lsb_release -cs) main" | \
  sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

# Install ROS 2 Humble
sudo apt-get update
sudo apt-get install ros-humble-desktop
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

## Step 2: Create ROS 2 Workspace

```bash
# Create workspace directory
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws

# Initialize workspace
colcon build --symlink-install
source install/setup.bash
```

## Step 3: Clone Required Repositories

```bash
cd ~/ros2_ws/src

# Clone ROBOTIS applications (includes Vuer)
git clone https://github.com/ROBOTIS-GIT/robotis_applications.git

# Copy or clone the MCAP recorder package
# Option A: If you have it locally
cp -r ~/ws2/robotis_mcap_recorder .

# Option B: Clone from repository (once available)
# git clone https://github.com/ROBOTIS-GIT/robotis_mcap_recorder.git
```

## Step 4: Install Dependencies

```bash
# Install system dependencies
sudo apt-get install \
  ros-humble-cv-bridge \
  ros-humble-sensor-msgs \
  ros-humble-trajectory-msgs \
  ros-humble-geometry-msgs \
  python3-opencv

# Install Python packages
pip install --upgrade pip
pip install mcap mcap-protobuf-support
pip install opencv-python
pip install numpy matplotlib  # For analysis tools
```

## Step 5: Build Workspace

```bash
cd ~/ros2_ws

# Install remaining dependencies
rosdep install -i --from-path src --rosdistro humble -y

# Build all packages
colcon build --symlink-install

# Source the setup
source install/setup.bash
```

## Step 6: Verify Installation

```bash
# Check ROS 2 installation
ros2 --version
# Should output: ROS 2 humble (...)

# Check Vuer package
ros2 pkg list | grep vuer
# Should show: robotis_vuer

# Check MCAP recorder package
ros2 pkg list | grep mcap
# Should show: robotis_mcap_recorder

# Verify Python packages
python3 -c "from mcap.writer import Writer; print('MCAP: OK')"
python3 -c "import cv2; print('OpenCV: OK')"
python3 -c "import rclpy; print('ROS 2 Python: OK')"
```

## Step 7: Configure Robot Network

### On Robot PC:

```bash
# Get your IP address
hostname -I
# Example output: 192.168.1.100

# Configure HTTPS (required for WebXR)
# The Vuer launch file should handle self-signed certificates,
# but verify that port 8012 is accessible

# Check firewall
sudo ufw allow 8012/tcp
sudo ufw allow 9090/tcp  # For additional ROS bridging if needed
```

### On Meta Quest 3:

1. Connect to the same WiFi/network as the robot PC
2. Note the robot PC's IP address (e.g., 192.168.1.100)
3. In Quest browser: Open `https://192.168.1.100:8012`

## Step 8: Basic Recording Test

```bash
# Terminal 1: Launch Vuer application
cd ~/ros2_ws
source install/setup.bash
ros2 launch robotis_vuer vr.launch.py model:=sh5

# Terminal 2: Launch recorders (in new terminal)
source install/setup.bash
ros2 launch robotis_mcap_recorder recorder_only.launch.py model:=sh5 auto_start:=false

# Terminal 3: Control recording (in another new terminal)
source install/setup.bash

# Check if services are available
ros2 service list | grep recording

# Start recording
ros2 service call /recording/start std_srvs/srv/SetBool "data: true"

# In VR, wave your hands or perform simple movements for 10 seconds

# Stop recording
ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"

# Check output
ls -lh ~/vuer_recordings/
```

## Step 9: Perform Your First Task Recording

### Task: Simple Pick and Place

```bash
# Terminal 1: Start Vuer
ros2 launch robotis_vuer vr.launch.py model:=sh5

# Terminal 2: Start recorders
ros2 launch robotis_mcap_recorder recorder_only.launch.py \
  model:=sh5 \
  output_dir:=~/my_recordings

# Terminal 3: Control recording
mkdir -p ~/my_recordings/pick_and_place_1
ros2 service call /recording/start std_srvs/srv/SetBool "data: true"

# In VR (on Meta Quest 3):
# 1. Connect to https://<robot-ip>:8012
# 2. Use hand tracking to identify an object
# 3. Grasp with left hand and move to target location
# 4. Use right hand to place at destination

# After task (back at terminal):
ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"

# Check recordings
ls -lh ~/my_recordings/pick_and_place_1/
```

## Troubleshooting Installation

### "ROS 2 command not found"

```bash
# Make sure ROS 2 is sourced
source /opt/ros/humble/setup.bash
source ~/ros2_ws/install/setup.bash

# Add to ~/.bashrc for permanent setup
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
echo "source ~/ros2_ws/install/setup.bash" >> ~/.bashrc
```

### "ModuleNotFoundError: No module named 'mcap'"

```bash
# Reinstall MCAP
pip install --upgrade --force-reinstall mcap

# Verify
python3 -c "from mcap.writer import Writer; print('OK')"
```

### "Cannot connect to robot: Connection refused"

1. Verify robot PC is running and accessible:
   ```bash
   ping <robot-ip>
   ```

2. Check if Vuer server is running:
   ```bash
   ros2 node list | grep vuer
   ```

3. Check network connectivity:
   ```bash
   netstat -tuln | grep 8012
   ```

4. Verify HTTPS/WSS (self-signed certificate):
   - On Meta Quest, you may need to accept certificate warning
   - Check browser console for SSL errors

### "Hand tracking not working in VR"

1. On Meta Quest 3:
   - Settings → Display → Hand Tracking → Enable
   - Settings → Apps & Data → Hand Tracking Data Access → Allow

2. Check ROS 2 topics:
   ```bash
   ros2 topic list | grep hand
   ros2 topic hz /vuer/*/hand_joints_*
   ```

### "MCAP file is empty or very small"

1. Verify data is flowing:
   ```bash
   ros2 topic echo /vuer/sh5/hand_joints_left
   ```

2. Check recorder node is running:
   ```bash
   ros2 node list | grep recorder
   ```

3. Monitor recording in real-time:
   ```bash
   ros2 topic hz /vuer/sh5/pose_l_wrist
   ```

## Advanced Configuration

### Custom Recording Paths

```bash
# Create organized recording structure
mkdir -p ~/robotics_data/{demonstrations,analysis,models}

# Record with custom path
ros2 launch robotis_mcap_recorder recorder_only.launch.py \
  model:=sh5 \
  output_dir:=~/robotics_data/demonstrations
```

### High-Performance Recording

```bash
# For long sessions or high-frequency data
ros2 launch robotis_mcap_recorder recorder_only.launch.py \
  model:=sh5 \
  output_dir:=/mnt/fast_storage  # Use SSD
  codec:=h265  # More efficient video compression
  fps:=20  # Reduce frame rate if storage is limited
```

### Batch Recording Script

```bash
#!/bin/bash
# record_batch.sh - Record multiple demonstrations

TASK="pick_and_place"
DEMOS=5
DURATION=30  # seconds

mkdir -p ~/robotics_data/$TASK

for i in $(seq 1 $DEMOS); do
    echo "Recording demonstration $i of $DEMOS..."
    
    ros2 service call /recording/start std_srvs/srv/SetBool "data: true"
    sleep $DURATION
    ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"
    
    # Brief pause between recordings
    sleep 3
done

echo "Batch recording complete!"
echo "Data saved to: ~/robotics_data/$TASK"
ls -lh ~/robotics_data/$TASK/
```

## Next Steps

1. **Analyze Recordings**: Use `examples/analyze_mcap.py` to examine recorded data
2. **Extract Trajectories**: Use `examples/extract_trajectories.py` for visualization
3. **Train Models**: Use MCAP data with your imitation learning pipeline
4. **Build Datasets**: Record multiple tasks for training data collection

## Additional Resources

- **ROBOTIS Documentation**: https://docs.robotis.com/
- **Vuer Documentation**: https://docs.vuer.ai/
- **ROS 2 Documentation**: https://docs.ros.org/
- **MCAP Format**: https://mcap.dev/

## Support

For issues:

1. Check the main README.md for troubleshooting
2. Review ROBOTIS documentation: https://docs.robotis.com/docs/systems/aiworker/introduction
3. Check Vuer GitHub: https://github.com/vuer-ai/vuer/issues
4. ROBOTIS Applications GitHub: https://github.com/ROBOTIS-GIT/robotis_applications/issues
