# Resource Templates

Example configuration files and templates for common use cases.

## ros2 Parameter Files

### High-Performance Recording (SSD Storage)

Save as `config/performance.yaml`:

```yaml
vr_mcap_recorder:
  ros__parameters:
    robot_model: "sh5"
    output_dir: "/mnt/nvme/vuer_recordings"
    buffer_size: 2000
    auto_start: false

vr_headset_camera_recorder:
  ros__parameters:
    camera_type: "stereo"
    codec: "h265"  # More efficient
    fps: 30
    quality: 90
    output_dir: "/mnt/nvme/vuer_recordings"
    auto_start: false
```

### Low-Storage Mode (Trajectory Only)

```yaml
vr_mcap_recorder:
  ros__parameters:
    robot_model: "sg2"  # Gripper/arm only
    output_dir: "~/vuer_recordings"
    buffer_size: 500
    auto_start: false
```

### Lightweight Recording (Low FPS Camera)

```yaml
vr_headset_camera_recorder:
  ros__parameters:
    camera_type: "stereo"
    codec: "mjpeg"  # Smaller file size
    fps: 15
    quality: 70
    output_dir: "~/vuer_recordings"
```

## Launch File Snippets

### Record with Custom Parameters

```python
from launch_ros.actions import Node

# MCAP recorder with custom params
vr_recorder = Node(
    package='robotis_mcap_recorder',
    executable='vr_mcap_recorder',
    name='vr_mcap_recorder',
    output='screen',
    parameters=[
        {
            'robot_model': LaunchConfiguration('model'),
            'output_dir': '/data/demonstrations',
            'buffer_size': 2000,
            'auto_start': True,
        }
    ]
)
```

### Conditional Camera Recording

```python
from launch.conditions import LaunchConditionBase

# Only record camera if not running on slow system
camera_recorder = Node(
    package='robotis_mcap_recorder',
    executable='vr_headset_camera_recorder',
    condition=IfCondition(LaunchConfiguration('record_video')),
    parameters=[...]
)
```

## Batch Recording Script

Save as `scripts/batch_record.sh`:

```bash
#!/bin/bash
# Batch record multiple demonstrations

TASK=$1
DEMO_COUNT=$2
DURATION=$3

if [ -z "$TASK" ] || [ -z "$DEMO_COUNT" ] || [ -z "$DURATION" ]; then
    echo "Usage: $0 <task_name> <demo_count> <duration_seconds>"
    echo "Example: $0 pick_and_place 10 30"
    exit 1
fi

mkdir -p ~/robotics_data/$TASK

echo "Recording $DEMO_COUNT demonstrations of '$TASK' (${DURATION}s each)"
echo "Output: ~/robotics_data/$TASK"

for i in $(seq 1 $DEMO_COUNT); do
    echo ""
    echo "=== Demonstration $i of $DEMO_COUNT ==="
    echo "Starting in 3 seconds..."
    sleep 3
    
    # Start recording
    ros2 service call /recording/start std_srvs/srv/SetBool "data: true" > /dev/null 2>&1
    ros2 service call /camera_recording/start std_srvs/srv/SetBool "data: true" > /dev/null 2>&1
    
    echo "Recording... (perform task in VR)"
    sleep $DURATION
    
    # Stop recording
    ros2 service call /recording/stop std_srvs/srv/SetBool "data: false" > /dev/null 2>&1
    ros2 service call /camera_recording/stop std_srvs/srv/SetBool "data: false" > /dev/null 2>&1
    
    echo "✓ Demo $i complete"
done

echo ""
echo "=========================================="
echo "✓ Batch recording complete!"
echo "Output: ~/robotics_data/$TASK"
ls -lh ~/robotics_data/$TASK/ | tail -10
```

Usage:
```bash
chmod +x scripts/batch_record.sh
./scripts/batch_record.sh pick_and_place 10 30
```

## Systemd Service (Auto-start on Boot)

Save as `config/vuer-recorder.service`:

```ini
[Unit]
Description=ROBOTIS Vuer MCAP Recorder
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$USER
WorkingDirectory=/home/$USER/ros2_ws
ExecStart=/bin/bash -c 'source install/setup.bash && \
  ros2 launch robotis_mcap_recorder recorder_only.launch.py \
  model:=sh5 auto_start:=false'
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Install:
```bash
sudo cp config/vuer-recorder.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable vuer-recorder.service
sudo systemctl start vuer-recorder.service
```

## Docker Compose (Optional)

For containerized deployment:

```yaml
version: '3.8'

services:
  robotis-vuer:
    image: robotis/vuer:latest
    ports:
      - "8012:8012"
    volumes:
      - ./recordings:/root/vuer_recordings
    environment:
      - ROS_DOMAIN_ID=0
      - MODEL=sh5
    command: ros2 launch robotis_vuer vr.launch.py model:=sh5

  mcap-recorder:
    image: robotis/mcap-recorder:latest
    depends_on:
      - robotis-vuer
    volumes:
      - ./recordings:/root/vuer_recordings
    environment:
      - ROS_DOMAIN_ID=0
      - ROBOT_MODEL=sh5
    command: ros2 launch robotis_mcap_recorder recorder_only.launch.py model:=sh5
```

## Data Processing Pipeline

Save as `scripts/process_recordings.py`:

```python
#!/usr/bin/env python3
"""Process and organize recorded MCAP files"""

from pathlib import Path
import json
from datetime import datetime
import argparse

def organize_recordings(directory):
    """Organize MCAP files by date and task"""
    recordings_dir = Path(directory)
    
    for mcap_file in recordings_dir.glob('*.mcap'):
        # Parse timestamp from filename
        # vuer_sh5_20240101_143022.mcap
        parts = mcap_file.stem.split('_')
        if len(parts) >= 4:
            date = parts[2]
            time = parts[3]
            
            # Create organized directory structure
            year = date[:4]
            month = date[4:6]
            day = date[6:8]
            
            organized_path = (
                recordings_dir / 'organized' / year / month / day
            )
            organized_path.mkdir(parents=True, exist_ok=True)
            
            # Move file
            new_path = organized_path / mcap_file.name
            mcap_file.rename(new_path)
            print(f"Organized: {new_path}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', default='~/vuer_recordings')
    args = parser.parse_args()
    organize_recordings(args.directory)
```

## Environment Setup

Save as `.env.example`:

```bash
# ROBOTIS Vuer MCAP Recorder Environment

export ROS_DOMAIN_ID=0
export ROS_LOCALHOST_ONLY=0
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Recording settings
export VUER_RECORDING_DIR=$HOME/robotics_data
export VUER_ROBOT_MODEL=sh5
export VUER_CAMERA_FPS=30
export VUER_BUFFER_SIZE=1000

# Network
export VUER_SERVER_IP=192.168.1.100
export VUER_SERVER_PORT=8012
```

Load with:
```bash
source .env
```

---

**Note**: Customize these templates for your specific setup and requirements.
