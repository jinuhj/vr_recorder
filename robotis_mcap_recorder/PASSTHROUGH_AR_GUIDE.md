# Mixed Reality / Passthrough Recording Guide

**See the real world while controlling robot arms - AR-style task recording**

## 🎯 What is Passthrough/Mixed Reality Mode?

Passthrough mode on Meta Quest 3 lets you see your real workspace while controlling the robot. Perfect for:
- Seeing objects you're manipulating
- Spatial awareness of your workspace
- Recording real-world context with task execution
- Natural AR experience during teleoperation

## 📋 Prerequisites

- **Meta Quest 3** VR headset
- **ROBOTIS AI Worker** or compatible robot
- **Passthrough cameras enabled** on Quest 3
- **robotis_mcap_recorder** package installed
- **robotis_vuer** application

## ⚙️ Enable Passthrough on Meta Quest 3

### **Step 1: On Your Quest 3 Headset**

```
1. Put on your headset
2. Go to: Settings → System → Developer
3. Look for: "Passthrough" or "Mixed Reality"
4. Toggle: ON
5. Adjust opacity if needed (1.0 = full real world view)
```

### **Step 2: Verify Passthrough Works**

```
1. From Settings, enable passthrough
2. Look around - you should see real world
3. Take off headset - passthrough camera lights should be visible on front
4. Clean cameras if view is dim
```

## 🚀 Launch with Passthrough Recording

### **Quick Start (Passthrough Enabled by Default)**

```bash
# Terminal 1: Launch Vuer
ros2 launch robotis_vuer vr.launch.py model:=sh5

# Terminal 2: Launch recorders WITH PASSTHROUGH
ros2 launch robotis_mcap_recorder recorder_only.launch.py \
  model:=sh5 \
  passthrough_mode:=true

# Terminal 3: Start recording
source ~/ros2_ws/install/setup.bash
ros2 service call /recording/start std_srvs/srv/SetBool "data: true"
```

### **Alternative: Launch Without Passthrough**

```bash
# Record VR view only (no passthrough)
ros2 launch robotis_mcap_recorder recorder_only.launch.py \
  model:=sh5 \
  passthrough_mode:=false
```

## 🎬 Workflow: Pick & Place with Passthrough

### **Step 1: Preparation**

```bash
# Create recording directory
mkdir -p ~/robotics_data/pick_and_place_demo

# Terminal 1: Start Vuer
cd ~/ros2_ws
source install/setup.bash
ros2 launch robotis_vuer vr.launch.py model:=sh5

# Terminal 2: Start recorders with passthrough
ros2 launch robotis_mcap_recorder recorder_only.launch.py \
  model:=sh5 \
  output_dir:=~/robotics_data/pick_and_place_demo \
  passthrough_mode:=true
```

### **Step 2: In VR on Meta Quest 3**

```
1. Open browser
2. Navigate to: https://<robot-pc-ip>:8012
3. Wait for scene to load
4. You should see:
   - Real workspace (via passthrough cameras)
   - Vuer robot visualization overlay
   - Your hands tracked in both views
```

### **Step 3: Start Recording**

```bash
# In Terminal 3:
ros2 service call /recording/start std_srvs/srv/SetBool "data: true"

# You'll see logging output:
# ✅ Started recording to: ~/robotics_data/pick_and_place_demo/vuer_sh5_20240101_143022.mcap
# 🎥 Passthrough Mode: ENABLED ✅
#    └─ Recording: YES 📹
#    └─ Opacity: 100% (full real world view)
```

### **Step 4: Perform Task in VR**

```
Task: Pick and place object (30 seconds)

Actions:
1. Look at real object on table (visible via passthrough)
2. Use hand tracking to position left arm over object
3. Close gripper to grasp object
4. Use right arm to point to destination location
5. Move object to destination
6. Release gripper
7. Step back

Everything you see:
- Real workspace (passthrough cameras)
- Your hands in 3D (tracked)
- Robot visualization (Vuer overlay)
- Arm movement
- All synchronized with timestamps
```

### **Step 5: Stop Recording**

```bash
# In Terminal 3:
ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"

# You'll see:
# ✓ Stopped recording. File: ~/robotics_data/pick_and_place_demo/vuer_sh5_20240101_143022.mcap
#   Duration: 30.45 seconds
#   Messages recorded: 2145
```

### **Step 6: Check Your Results**

```bash
# List files created
ls -lh ~/robotics_data/pick_and_place_demo/

# You should see:
# -rw-r--r-- vuer_sh5_20240101_143022.mcap              (15 MB) ← All trajectory data
# -rw-r--r-- vuer_camera_left_20240101_143022.mp4       (95 MB) ← Left passthrough camera
# -rw-r--r-- vuer_camera_right_20240101_143022.mp4      (95 MB) ← Right passthrough camera
```

## 📹 What Gets Recorded

### **MCAP File (Trajectories)**
- **Hand joints** (left/right, 20 DOF each)
- **Arm poses** (wrist and shoulder position + orientation)
- **Trajectory commands** (arm movements, gripper commands)
- **Gripper force/position**
- **Base velocity** (if mobile)
- **All timestamps** synchronized with camera video

### **Video Files (Passthrough Cameras)**
- **Left camera video** - Passthrough camera from left side
- **Right camera video** - Passthrough camera from right side
- **What you see in VR** - Real world + Vuer overlay
- **Synchronized timestamps** - Aligned with MCAP data

## 📊 Analyzing Your Recording

### **View Statistics**

```bash
python3 ~/ros2_ws/src/robotis_mcap_recorder/examples/analyze_mcap.py \
  ~/robotics_data/pick_and_place_demo/vuer_sh5_20240101_143022.mcap

# Output:
# Hand joint trajectories
# Pose ranges and speeds
# Duration and message rates
# Detailed statistics
```

### **Visualize Trajectories**

```bash
python3 ~/ros2_ws/src/robotis_mcap_recorder/examples/extract_trajectories.py \
  ~/robotics_data/pick_and_place_demo/vuer_sh5_20240101_143022.mcap \
  --plot --csv

# Creates:
# - trajectory.png (3D arm motion visualization)
# - pose_*.csv (trajectory data files)
```

### **Review Video with Data**

```bash
# Play the passthrough video to see what happened
ffplay ~/robotics_data/pick_and_place_demo/vuer_camera_left_20240101_143022.mp4

# This shows:
# - Your actual hands
# - Objects in workspace
# - Everything you saw during task
# - Synchronized with recorded arm data
```

## 🎯 Multiple Demonstrations

Record 5 demonstrations of the same task:

```bash
#!/bin/bash
# save as: record_5_demos.sh

for i in {1..5}; do
  echo "=== Demo $i/5 ==="
  
  ros2 service call /recording/start std_srvs/srv/SetBool "data: true"
  echo "Recording... Perform task (30 seconds)"
  sleep 30
  ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"
  
  echo "✓ Demo $i complete"
  sleep 5  # Pause between demos
done

echo "All 5 demonstrations recorded!"
ls -lh ~/robotics_data/pick_and_place_demo/ | grep vuer_sh5
```

## 🛠️ Configuration Options

### **Recording Settings**

```bash
# Standard quality (default)
ros2 launch robotis_mcap_recorder recorder_only.launch.py \
  model:=sh5 \
  passthrough_mode:=true \
  codec:=h264 \
  fps:=30

# High quality (larger files)
ros2 launch robotis_mcap_recorder recorder_only.launch.py \
  model:=sh5 \
  passthrough_mode:=true \
  codec:=h265 \
  fps:=30

# Low storage (smaller files)
ros2 launch robotis_mcap_recorder recorder_only.launch.py \
  model:=sh5 \
  passthrough_mode:=true \
  codec:=h265 \
  fps:=15
```

### **Passthrough Specific**

```bash
# Full opacity (100% real world, 0% virtual)
ros2 run robotis_mcap_recorder vr_headset_camera_recorder \
  --ros-args \
  -p passthrough_mode:=true \
  -p passthrough_opacity:=1.0 \
  -p record_passthrough:=true

# 50% blended (real world + VR overlay equally visible)
ros2 run robotis_mcap_recorder vr_headset_camera_recorder \
  --ros-args \
  -p passthrough_mode:=true \
  -p passthrough_opacity:=0.5
```

## ⚠️ Passthrough Best Practices

| Practice | Why | Benefit |
|----------|-----|---------|
| **Clean cameras before recording** | Dust/smudges reduce video quality | Clear passthrough video |
| **Good workspace lighting** | Cameras need light to see workspace | Better visibility of objects |
| **Stable wired network** | WiFi can drop frames | Smooth real-time video |
| **Organized workspace** | Clear space shows task context | Better for analysis |
| **Multiple takes** | People make mistakes, robots learn variations | Better training dataset |

## 🐛 Troubleshooting Passthrough

| Problem | Solution |
|---------|----------|
| "Passthrough is dark/dim" | Clean Quest 3 cameras; increase workspace lighting |
| "No passthrough video, only VR" | Settings → System → Developer → Passthrough ON |
| "Passthrough is blurry" | Camera focus issue; move objects; clean lens |
| "Latency between hands and display" | Use wired Ethernet; reduce FPS to 15 |
| "Passthrough video has low quality" | Use better lighting; try H.265 codec |
| "Can't see VR overlay with passthrough" | VR scene should be semi-transparent; check opacity |

## 💡 Tips for Great Recordings

1. **Lighting**: Good lighting on workspace makes passthrough clearer
2. **Camera Distance**: Keep Quest 3 cameras pointed at objects (not away)
3. **Clutter**: Clean workspace shows task clearly
4. **Speed**: Move slowly for smoother recordings (allows better detail)
5. **Repeatability**: Record same task multiple times for dataset
6. **Notes**: Document what you're doing (add metadata after)

## 📊 Example Output Structure

```
~/robotics_data/
├── pick_and_place_demo/
│   ├── demo_1/
│   │   ├── vuer_sh5_20240101_143022.mcap       ← Trajectories
│   │   ├── vuer_camera_left_20240101_143022.mp4  ← Passthrough left
│   │   ├── vuer_camera_right_20240101_143022.mp4 ← Passthrough right
│   │   └── demo_1_metadata.json                 ← Task info
│   ├── demo_2/
│   │   ├── ...
│   ├── demo_3/
│   └── ...
├── assembly_task/
└── inspection_task/
```

## 🎓 Use Cases

### **Training Data Collection**
```
Record 10-20 demonstrations of task
Mix of successful and near-failure attempts
Different operators and variations
Perfect for imitation learning
```

### **Task Analysis**
```
Record successful vs unsuccessful attempts
Compare passthrough video with trajectories
Understand operator strategy
Identify common mistakes
```

### **Robot Programming**
```
Record human demonstration
Extract trajectories from MCAP
Replay on actual robot
Teach robot exact human motion
```

### **Validation & Testing**
```
Record task execution with context
Verify robot performed correctly
Document task performance
Create performance baseline
```

## 🚀 Next Steps

1. **Enable passthrough** on your Meta Quest 3 (Settings → Developer)
2. **Test with a simple gesture** (wave hand, see it in passthrough)
3. **Record your first task** using the pick & place workflow above
4. **Analyze the results** using provided analysis tools
5. **Build your dataset** with multiple demonstrations

## 📖 Related Documentation

- [README.md](README.md) - Complete package documentation
- [QUICK_START.md](QUICK_START.md) - 5-minute quick setup
- [SETUP_GUIDE.md](SETUP_GUIDE.md) - Full installation guide
- [examples/](examples/) - Analysis and visualization scripts

---

**Happy recording in mixed reality! 🎥🌍**
