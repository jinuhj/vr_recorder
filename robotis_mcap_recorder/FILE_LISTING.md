# Complete File Listing

This document describes all files created in the `robotis_mcap_recorder` package.

## Directory Structure

```
/home/jjoo/ws2/robotis_mcap_recorder/
│
├── 📄 Package Configuration Files
│   ├── package.xml                      ROS 2 package metadata
│   ├── setup.py                         Python package setup script
│   └── setup.cfg                        Python setup configuration
│
├── 📖 Documentation Files
│   ├── README.md                        Main comprehensive documentation
│   ├── QUICK_START.md                   5-minute quick start guide
│   ├── SETUP_GUIDE.md                   Complete installation instructions
│   ├── SOLUTION_OVERVIEW.md             High-level solution architecture
│   ├── RESOURCES.md                     Configuration templates & examples
│   ├── FILE_LISTING.md                  This file
│   └── LICENSE                          Apache 2.0 license
│
├── 📦 Main Python Package (robotis_mcap_recorder/)
│   ├── __init__.py                      Package initialization
│   │
│   ├── 🎯 Core Recording Nodes
│   ├── vr_mcap_recorder.py              Main MCAP trajectory recorder node
│   │   • Subscribes to: hand joints, arm poses, trajectories, base velocity
│   │   • Outputs: MCAP files with all robot teleoperation data
│   │   • Entry point: ros2 run robotis_mcap_recorder vr_mcap_recorder
│   │
│   └── vr_headset_camera_recorder.py    VR headset camera recorder node
│       • Subscribes to: stereo camera feeds from Meta Quest 3
│       • Outputs: H.264/H.265/MJPEG video files (left + right)
│       • Entry point: ros2 run robotis_mcap_recorder vr_headset_camera_recorder
│
├── 🚀 Launch Files (launch/)
│   ├── vuer_with_recording.launch.py    Combined Vuer + recording system
│   │   Usage: ros2 launch robotis_mcap_recorder vuer_with_recording.launch.py model:=sh5
│   │
│   └── recorder_only.launch.py          Recorders only (standalone)
│       Usage: ros2 launch robotis_mcap_recorder recorder_only.launch.py model:=sh5
│
├── 📊 Examples & Utilities (examples/)
│   ├── analyze_mcap.py                  Generate statistics and reports from MCAP files
│   │   Usage: python3 analyze_mcap.py recording.mcap report.json
│   │   • Analyzes: hand joints, poses, trajectories, timing
│   │   • Outputs: JSON report with statistics
│   │
│   ├── basic_recording.py               Simple recording control example
│   │   Usage: python3 basic_recording.py
│   │   • Demonstrates: Start/stop recording, batch recording
│   │   • Shows: How to use ROS 2 service calls
│   │
│   ├── extract_trajectories.py          Extract and visualize trajectory data
│   │   Usage: python3 extract_trajectories.py recording.mcap --plot --csv
│   │   • Options: --plot (3D visualization), --csv (export data)
│   │   • Outputs: PNG plots, CSV trajectory files
│   │
│   └── record_metadata.py               Create metadata JSON for recordings
│       Usage: python3 record_metadata.py recording.mcap task_name operator
│       • Outputs: JSON file with recording metadata
│
├── 📁 Resource Files (resource/)
│   └── README.md                        Guide to using package resources
│
└── 📋 Development Files
    ├── .gitignore                       (create if needed)
    ├── CHANGELOG.rst                    Version history
    └── test/                            (create for unit tests)
```

## File Descriptions

### Configuration Files

#### `package.xml`
- ROS 2 package manifest
- Declares dependencies: rclpy, std_msgs, geometry_msgs, trajectory_msgs, cv_bridge, mcap
- Defines executable entry points
- License: Apache-2.0

#### `setup.py`
- Python package installation configuration
- Defines entry points for command-line executables
- Includes console_scripts for:
  - `vr_mcap_recorder` → `robotis_mcap_recorder.vr_mcap_recorder:main`
  - `vr_headset_camera_recorder` → `robotis_mcap_recorder.vr_headset_camera_recorder:main`

### Core Recording Nodes

#### `robotis_mcap_recorder/vr_mcap_recorder.py` (~600 lines)

**Purpose**: Record all dual-arm robot teleoperation data to MCAP format

**Key Classes**:
- `VRMCAPRecorder(Node)` - Main ROS 2 node

**Subscriptions**:
- `/left_hand/hand_joint_pos` - Left hand joint positions (JointState)
- `/right_hand/hand_joint_pos` - Right hand joint positions
- `/l_wrist_rviz_pose` - Left wrist pose (PoseStamped)
- `/r_wrist_rviz_pose` - Right wrist pose
- `/l_shoulder_pose` - Left shoulder pose
- `/r_shoulder_pose` - Right shoulder pose
- `/head_pose` - Head pose (SH5 only)
- `/{left,right}_{arm,gripper}_controller/joint_trajectory` - Trajectory commands
- `/cmd_vel` - Base velocity commands (SH5 only)
- `/reactivate` - Teleoperation enable/disable signal

**Publications**:
- `/recording/status` - Bool indicating recording active/inactive

**Services**:
- `/recording/start` - Trigger to start recording
- `/recording/stop` - Trigger to stop recording

**Parameters**:
- `output_dir` - Where to save MCAP files (default: ~/vuer_recordings)
- `robot_model` - Model type: sh5, sg2, or hx5
- `auto_start` - Start recording immediately on node startup
- `buffer_size` - Messages to buffer before writing to disk

**Output Format**: JSON messages serialized in MCAP format with ROS timestamps

#### `robotis_mcap_recorder/vr_headset_camera_recorder.py` (~450 lines)

**Purpose**: Record VR headset stereo camera feeds (Meta Quest 3)

**Key Classes**:
- `VRHeadsetCameraRecorder(Node)` - Camera recording ROS 2 node

**Subscriptions**:
- `/vuer/stereo_camera/left/image_raw` - Left camera feed (Image)
- `/vuer/stereo_camera/right/image_raw` - Right camera feed

**Publications**:
- `/camera_recording/status` - Bool indicating camera recording status

**Services**:
- `/camera_recording/start` - Start camera recording
- `/camera_recording/stop` - Stop camera recording

**Parameters**:
- `output_dir` - Output directory for video files
- `camera_type` - stereo, left_only, or right_only
- `codec` - h264, h265, mjpeg, or png
- `fps` - Frame rate (default: 30)
- `quality` - JPEG quality for PNG mode (default: 85)
- `auto_start` - Auto-start camera recording
- `sync_with_trajectory` - Sync timestamps with trajectory recording

**Output Format**: MP4/AVI video files or PNG image sequences

### Launch Files

#### `launch/vuer_with_recording.launch.py`

**Purpose**: Complete integrated launch - Vuer + both recording nodes

**Usage**: `ros2 launch robotis_mcap_recorder vuer_with_recording.launch.py model:=sh5`

**Arguments**:
- `model` - sh5, sg2, or hx5
- `robot_model` - Robot model for recorder
- `output_dir` - Recording output directory
- `auto_start` - Automatically start recording
- `record_camera` - Enable/disable camera recording

**What It Launches**:
1. Vuer VR application (from robotis_vuer package)
2. VR MCAP Recorder node
3. VR Headset Camera Recorder node (if enabled)

#### `launch/recorder_only.launch.py`

**Purpose**: Launch recorders only (without Vuer) - for separation of concerns

**Usage**: `ros2 launch robotis_mcap_recorder recorder_only.launch.py model:=sh5`

**Arguments**:
- `model` - Robot model
- `output_dir` - Output directory
- `auto_start` - Auto-start recording
- `camera_type` - stereo, left_only, right_only
- `codec` - h264, h265, mjpeg, or png

**What It Launches**:
1. VR MCAP Recorder node
2. VR Headset Camera Recorder node

### Analysis & Utility Scripts

#### `examples/analyze_mcap.py` (~250 lines)

**Purpose**: Analyze MCAP recordings and generate statistics

**Functions**:
- `read_mcap_file(filepath)` - Load MCAP and organize by topic
- `analyze_hand_joints(messages)` - Statistics on hand motion
- `analyze_poses(messages)` - Statistics on end-effector poses
- `generate_report(mcap_file, output_file)` - Create full analysis report

**Usage**: `python3 examples/analyze_mcap.py recording.mcap [output.json]`

**Outputs**:
- Console report with statistics
- Optional JSON file with detailed analysis

#### `examples/basic_recording.py` (~150 lines)

**Purpose**: Demonstrate recording control via ROS 2 services

**Classes**:
- `RecordingController(Node)` - Service client for recording control

**Methods**:
- `start_recording()` - Begin capture
- `stop_recording()` - End capture
- `record_demonstration(duration, name)` - Record single demo

**Usage**: `python3 examples/basic_recording.py`

**Examples Included**:
- Simple 10-second recording
- Batch recording (3 demonstrations)

#### `examples/extract_trajectories.py` (~300 lines)

**Purpose**: Extract trajectory data and create visualizations

**Functions**:
- `read_mcap_file(filepath)` - Load MCAP data
- `extract_trajectory(messages)` - Convert to numpy arrays
- `plot_3d_trajectory(mcap_file, output_file)` - Create 3D plots
- `export_to_csv(mcap_file, output_dir)` - Export to CSV format

**Usage**: `python3 examples/extract_trajectories.py recording.mcap --plot --csv`

**Outputs**:
- PNG plots of arm trajectories
- CSV files with trajectory data

#### `examples/record_metadata.py` (~100 lines)

**Purpose**: Create JSON metadata files for recordings

**Functions**:
- `create_metadata(mcap_file, metadata)` - Generate metadata JSON
- `load_metadata(mcap_file)` - Read existing metadata

**Usage**: `python3 examples/record_metadata.py recording.mcap task_name operator`

**Output**: `recording_metadata.json` with recording information

### Documentation Files

#### `README.md` (~600 lines)

**Contents**:
- Complete overview of the system
- Installation instructions
- Quick start examples
- Configuration parameters
- Performance tips
- Troubleshooting guide
- References and resources

#### `QUICK_START.md` (~80 lines)

**Contents**:
- 5-minute setup
- Fastest command sequence
- Basic troubleshooting
- Common commands table

#### `SETUP_GUIDE.md` (~400 lines)

**Contents**:
- Step-by-step installation
- ROS 2 setup
- Workspace creation
- Dependency installation
- Verification procedures
- Network configuration
- First task recording walkthrough
- Detailed troubleshooting

#### `SOLUTION_OVERVIEW.md` (~350 lines)

**Contents**:
- Architecture overview
- File structure description
- Data format specification
- Quick command reference
- Common use cases
- Performance specifications
- System requirements

#### `RESOURCES.md` (~400 lines)

**Contents**:
- ROS 2 parameter templates
- Launch file snippets
- Batch recording scripts
- Systemd service configuration
- Docker compose example
- Data processing pipeline
- Environment setup examples

### Resource Directory

#### `resource/README.md`

**Contents**:
- Guide to package resources
- Example directory structure
- How to use resources in code
- Suggestions for resource organization

## Statistics

| Metric | Count |
|--------|-------|
| Total files created | 22 |
| Python files | 7 |
| Documentation files | 7 |
| Configuration files | 3 |
| Launch files | 2 |
| Example scripts | 4 |
| **Total lines of code** | **~2,500** |
| **Total documentation lines** | **~2,000** |

## Usage Workflows

### Workflow 1: Simple Recording Session

1. Run: `ros2 launch robotis_vuer vr.launch.py model:=sh5`
2. Run: `ros2 launch robotis_mcap_recorder recorder_only.launch.py model:=sh5`
3. Service: `/recording/start`
4. Perform task in VR
5. Service: `/recording/stop`
6. Find files in: `~/vuer_recordings/`

### Workflow 2: Batch Training Data Collection

1. Prepare: `mkdir ~/robotics_data/my_task`
2. Launch: Recording nodes with `output_dir:=~/robotics_data/my_task`
3. Repeat: `examples/basic_recording.py` or batch script
4. Analyze: `examples/analyze_mcap.py ~/robotics_data/my_task/*.mcap`
5. Export: `examples/extract_trajectories.py ... --csv`
6. Train: Use exported data for ML model training

### Workflow 3: Task Analysis

1. Record: Session using recording node
2. Analyze: `python3 examples/analyze_mcap.py recording.mcap report.json`
3. Visualize: `python3 examples/extract_trajectories.py recording.mcap --plot`
4. Export: `python3 examples/extract_trajectories.py recording.mcap --csv`
5. Compare: Multiple sessions to find patterns

## Next Steps

1. Review **QUICK_START.md** for immediate use
2. Follow **SETUP_GUIDE.md** for complete installation
3. Run examples in **examples/** directory
4. Create your first recording using **README.md**
5. Analyze using provided analysis tools
6. Build your dataset for training

---

**Complete Package Ready for Deployment** ✅

All files are properly documented and organized for professional use.
