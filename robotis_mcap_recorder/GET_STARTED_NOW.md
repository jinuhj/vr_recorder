# 🚀 Get Started Now - AR-Style Recording in 3 Terminal Commands

**Goal**: Record robot arm control with real-world passthrough video from Meta Quest 3

---

## ✅ Prerequisites Check

Before you start, verify you have:

```bash
# Check ROS 2 installed
ros2 --version
# Should show: ROS 2 humble (or newer)

# Check package built
ros2 pkg list | grep robotis_mcap_recorder
# Should show: robotis_mcap_recorder

# Check MCAP installed
python3 -c "from mcap.writer import Writer; print('✓ MCAP OK')"

# Check OpenCV installed
python3 -c "import cv2; print('✓ OpenCV OK')"

# Check Meta Quest 3 is available on network
ping <robot-pc-ip>
# Should respond
```

---

## 🎧 Enable Passthrough on Meta Quest 3 (One-time Setup)

**On your Quest 3 headset, do this once:**

```
1. Settings
2. System
3. Developer
4. Look for "Passthrough" or "Mixed Reality"
5. Toggle: ON
```

✅ Now passthrough is enabled. You'll see real world when you put on the headset.

---

## 🚀 Record Your First Task (3 Terminals)

### **Terminal 1: Launch Vuer**

```bash
source ~/ros2_ws/install/setup.bash
ros2 launch robotis_vuer vr.launch.py model:=sh5
```

**Expected output:**
```
[INFO] Starting Vuer VR application
[INFO] Listening on https://0.0.0.0:8012
[INFO] Waiting for WebXR connections...
```

### **Terminal 2: Launch Recorders with Passthrough**

```bash
source ~/ros2_ws/install/setup.bash
ros2 launch robotis_mcap_recorder recorder_only.launch.py model:=sh5 passthrough_mode:=true
```

**Expected output:**
```
[INFO] VR Headset Camera Recorder initialized
[INFO] 🎥 Passthrough Mode: ENABLED ✅
[INFO] Opacity: 100% (0=VR, 1=Real)
[INFO] Recording: YES 📹
[INFO] 💡 AR Mode: See real world while recording arm movements
```

### **Terminal 3: Start Recording When Ready**

```bash
source ~/ros2_ws/install/setup.bash

# Wait for signals that system is ready, then:
ros2 service call /recording/start std_srvs/srv/SetBool "data: true"
```

**Expected output:**
```
✓ Started recording to: ~/vuer_recordings/vuer_sh5_20240101_143022.mcap
✓ Recording started
```

---

## 🎯 On Your Meta Quest 3 Headset

1. **Put on the headset** - You should see your real workspace (passthrough)
2. **Open browser** - Navigate to: `https://<robot-pc-ip>:8012`
   - Replace `<robot-pc-ip>` with actual IP (e.g., `192.168.1.100`)
   - You might see HTTPS warning - accept it
3. **Wait for scene** - Should load in 2-3 seconds
4. **You'll see:**
   - Real workspace (via passthrough cameras)
   - Vuer robot visualization overlay
   - Your hands tracked in 3D

---

## 🎬 Perform Your Task (Terminal 3)

After starting recording, do this for 30 seconds:

```
Example: Pick and place object

1. Look at real object on table (you can see it!)
2. Reach with left hand and grasp object
3. Point right hand to destination location
4. Move object to destination
5. Release gripper
6. Step back
```

**What's being recorded:**
- ✓ Passthrough video (left camera)
- ✓ Passthrough video (right camera)
- ✓ Hand joint positions (both hands)
- ✓ Arm poses (wrist, shoulder)
- ✓ Gripper commands
- ✓ All synchronized with timestamps

---

## 🛑 Stop Recording (Terminal 3)

```bash
ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"
```

**Expected output:**
```
✓ Stopped recording. File: ~/vuer_recordings/vuer_sh5_20240101_143022.mcap
  Duration: 30.45 seconds
  Messages recorded: 2145
```

---

## 📁 Check Your Results

```bash
# List all files created
ls -lh ~/vuer_recordings/

# You should see three files:
# -rw-r--r-- vuer_sh5_20240101_143022.mcap           (15 MB)  ← Trajectories
# -rw-r--r-- vuer_camera_left_20240101_143022.mp4    (95 MB)  ← Left passthrough
# -rw-r--r-- vuer_camera_right_20240101_143022.mp4   (95 MB)  ← Right passthrough
```

---

## 📊 Analyze Your Recording

```bash
# Generate statistics report
python3 ~/ros2_ws/src/robotis_mcap_recorder/examples/analyze_mcap.py \
  ~/vuer_recordings/vuer_sh5_*.mcap

# This shows:
# - Hand joint trajectories
# - Pose ranges and velocities
# - Recording duration
# - Message rates (Hz)
```

---

## 🎥 Watch Your Passthrough Video

```bash
# Play the left camera video
ffplay ~/vuer_recordings/vuer_camera_left_*.mp4

# You'll see:
# - Your actual hands
# - Objects in workspace
# - Everything you saw during task
# - Perfectly synchronized with MCAP data
```

---

## 📊 Visualize Arm Trajectories

```bash
# Extract and plot 3D trajectories
python3 ~/ros2_ws/src/robotis_mcap_recorder/examples/extract_trajectories.py \
  ~/vuer_recordings/vuer_sh5_*.mcap --plot --csv

# Creates:
# - trajectory.png (3D visualization)
# - CSV files with trajectory data
```

---

## 🔁 Record Multiple Demonstrations

Once you succeed with one recording, do it again! Record 5-10 demonstrations:

```bash
# Repeat the 3-terminal process multiple times
# Each time you'll get:
# - New MCAP file with trajectory data
# - New passthrough video (left + right)
```

**Perfect for building training datasets!**

---

## ⚠️ Troubleshooting

| Problem | Solution |
|---------|----------|
| "Connection refused" | Terminal 1: Check Vuer is running, shows "Listening on" |
| "Passthrough is dark" | Clean Quest 3 cameras, add workspace lighting |
| "No passthrough enabled" | Settings → Developer → Passthrough → ON |
| "HTTPS warning" | Accept certificate on Quest browser |
| "No video files created" | Check Terminal 2: Camera recorder node running |
| "MCAP file empty" | Check `ros2 topic echo /vuer/sh5/hand_joints_left` has data |

---

## 📖 More Information

- **Full workflow**: [PASSTHROUGH_AR_GUIDE.md](PASSTHROUGH_AR_GUIDE.md)
- **Quick reference**: [PASSTHROUGH_QUICK_REF.md](PASSTHROUGH_QUICK_REF.md)
- **Complete guide**: [README.md](README.md)
- **Setup help**: [SETUP_GUIDE.md](SETUP_GUIDE.md)

---

## 🎯 What You Just Did

Congratulations! You just:

✅ Enabled passthrough/mixed reality on Quest 3  
✅ Launched VR application with hand tracking  
✅ Started recording system with camera support  
✅ Performed task with real-world visual context  
✅ Recorded:
  - Complete arm/hand trajectory data (MCAP)
  - Stereo passthrough video (left + right)
  - All synchronized with timestamps  

**This is AR-style robot learning data!**

---

## 🚀 Next Steps

1. **Record more demonstrations** - Build a dataset with 10+ examples
2. **Try different tasks** - Assembly, inspection, manipulation
3. **Analyze patterns** - Use analysis tools to understand execution
4. **Compare attempts** - Successful vs learning opportunities
5. **Train models** - Use MCAP data for imitation learning

---

## 💾 Storage Estimate

For continuous recording:
- **Trajectory data**: ~20 MB per minute
- **Passthrough video**: ~300 MB per minute (stereo H.264)
- **Total**: ~320 MB per minute

Plan accordingly for batch recording sessions!

---

## ✨ You're Ready!

Everything is set up and tested. Start with the 3-terminal workflow above and you'll be recording AR-style task execution immediately.

**Happy recording! 🎥🌍**

