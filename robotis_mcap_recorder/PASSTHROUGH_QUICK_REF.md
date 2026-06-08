# Passthrough/Mixed Reality - Quick Reference Card

## 🚀 One-Command Start

```bash
# Terminal 1
ros2 launch robotis_vuer vr.launch.py model:=sh5

# Terminal 2  
ros2 launch robotis_mcap_recorder recorder_only.launch.py model:=sh5 passthrough_mode:=true

# Terminal 3
ros2 service call /recording/start std_srvs/srv/SetBool "data: true"
# Perform task (30 seconds)
ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"

# Check results
ls -lh ~/vuer_recordings/
```

---

## 🎯 On Meta Quest 3

### Enable Passthrough
```
Settings → System → Developer → Passthrough → ON
```

### In Browser
```
URL: https://<robot-ip>:8012
You see: Real world + Vuer robot overlay
Hand tracking: Automatically tracked
```

---

## 📁 Files Created

| File | Size | Content |
|------|------|---------|
| `vuer_sh5_*.mcap` | 10-20 MB | All trajectory + hand data |
| `vuer_camera_left_*.mp4` | 100+ MB | Left passthrough video |
| `vuer_camera_right_*.mp4` | 100+ MB | Right passthrough video |

---

## 🔧 Key Parameters

```bash
# Full control version:
ros2 run robotis_mcap_recorder vr_headset_camera_recorder \
  --ros-args \
  -p passthrough_mode:=true \           # Enable/disable
  -p passthrough_opacity:=1.0 \          # 0=VR only, 1=100% real world
  -p record_passthrough:=true \          # Record video or monitor only
  -p fps:=30 \                           # Frame rate
  -p codec:=h264                         # h264, h265, mjpeg
```

---

## 📊 Analyze Your Recording

```bash
# Statistics
python3 examples/analyze_mcap.py ~/vuer_recordings/vuer_sh5_*.mcap

# Visualize & export
python3 examples/extract_trajectories.py ~/vuer_recordings/vuer_sh5_*.mcap --plot --csv

# Watch passthrough video
ffplay ~/vuer_recordings/vuer_camera_left_*.mp4
```

---

## 💾 Batch Recording (Multiple Demos)

```bash
#!/bin/bash
for i in {1..5}; do
  echo "Demo $i..."
  ros2 service call /recording/start std_srvs/srv/SetBool "data: true"
  sleep 30
  ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"
  sleep 5
done
```

---

## ⚠️ Quick Troubleshooting

| Issue | Fix |
|-------|-----|
| Passthrough dark | Clean cameras, better lighting |
| Passthrough not showing | Settings → Developer → Passthrough ON |
| No video files | Check `ros2 topic list \| grep camera` |
| Empty MCAP | Verify `ros2 topic echo /vuer/sh5/hand_joints_left` |

---

## 🎬 Typical Workflow

```
1. Enable passthrough (Quest settings)
2. Launch Vuer + recorders (2 terminals)
3. Connect Quest to https://<ip>:8012
4. Start recording (service call)
5. Perform 30-second task
6. Stop recording
7. Analyze files
8. Repeat for multiple demos
```

---

**Full guide**: See [PASSTHROUGH_AR_GUIDE.md](PASSTHROUGH_AR_GUIDE.md)

