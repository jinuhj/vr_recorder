# Quick Start Guide - ROBOTIS MCAP Recorder

**5-minute setup to start recording VR teleoperation data**

## Prerequisites
- ✅ ROS 2 Humble installed
- ✅ robotis_mcap_recorder package built (`colcon build --packages-select robotis_mcap_recorder`)
- ✅ robotis_vuer package built
- ✅ Meta Quest 3 on same network as robot PC
- ✅ Dependencies installed (`pip install mcap opencv-python`)

## The Fastest Way

```bash
# Terminal 1: Start Vuer
source ~/ros2_ws/install/setup.bash
ros2 launch robotis_vuer vr.launch.py model:=sh5

# Terminal 2: Start recorders
ros2 launch robotis_mcap_recorder recorder_only.launch.py model:=sh5

# Terminal 3: Control recording
source ~/ros2_ws/install/setup.bash
ros2 service call /recording/start std_srvs/srv/SetBool "data: true"

# [Perform task in VR]

ros2 service call /recording/stop std_srvs/srv/SetBool "data: false"

# Check files
ls -lh ~/vuer_recordings/
```

## In VR (Meta Quest 3)

1. Open browser
2. Go to: `https://<robot-pc-ip>:8012`
3. Wait for 3D scene
4. Use **hand tracking** to control robot arms
5. Perform task
6. Back at terminal, stop recording

## File Locations

```
~/vuer_recordings/
├── vuer_sh5_20240101_143022.mcap          ← Arm & hand trajectory data
├── vuer_camera_left_20240101_143022.mp4   ← Left camera feed
└── vuer_camera_right_20240101_143022.mp4  ← Right camera feed
```

## Analyze Results

```bash
# View recording statistics
python3 ~/ros2_ws/src/robotis_mcap_recorder/examples/analyze_mcap.py \
  ~/vuer_recordings/vuer_sh5_20240101_143022.mcap

# Extract and plot trajectories
python3 ~/ros2_ws/src/robotis_mcap_recorder/examples/extract_trajectories.py \
  ~/vuer_recordings/vuer_sh5_20240101_143022.mcap --plot --csv
```

## Common Commands

| Task | Command |
|------|---------|
| List active nodes | `ros2 node list` |
| List topics | `ros2 topic list` |
| Monitor hand data | `ros2 topic echo /vuer/sh5/hand_joints_left` |
| Check recording status | `ros2 param list /vr_mcap_recorder` |
| Auto-start recording | Add `auto_start:=true` to launch command |
| Change robot model | `model:=sg2` or `model:=hx5` |
| Custom output dir | `output_dir:=/path/to/data` |

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "Connection refused" | Robot PC must be running Vuer launch |
| "HTTPS certificate warning" | Accept warning on Quest 3 browser |
| Empty MCAP file | Check `ros2 topic hz /vuer/sh5/pose_*` returns data |
| Camera not recording | Verify `/vuer/stereo_camera/*` topics exist |
| Slow performance | Use wired Ethernet, reduce FPS to 15 |

## Next Steps

- 📖 Read [SETUP_GUIDE.md](SETUP_GUIDE.md) for complete installation
- 📚 See [README.md](README.md) for full documentation
- 🔧 Check [examples/](examples/) for analysis scripts
- 🚀 Record multiple tasks to build a dataset

---

**Need help?** See SETUP_GUIDE.md → Troubleshooting section
